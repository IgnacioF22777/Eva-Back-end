"""Puente de sesión móvil: solo un JWT de acceso válido crea una sesión Django."""
from datetime import datetime, timezone as dt_timezone

from django.conf import settings
from django.contrib.auth import login
from django.middleware.csrf import get_token
from django.utils import timezone
from drf_spectacular.utils import extend_schema, OpenApiResponse
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication
from seguridadAPP.perfiles import perfil_de


@extend_schema(
    tags=["Autenticación"],
    summary="Abrir sesión web desde SGR Móvil",
    request=None,
    responses={204: OpenApiResponse(description="Sesión web creada mediante cookies."),
               401: OpenApiResponse(description="Token de acceso no válido."),
               403: OpenApiResponse(description="Cuenta sin acceso al sistema.")},
)
@api_view(["POST"])
@authentication_classes([JWTAuthentication])
@permission_classes([IsAuthenticated])
def abrir_sesion_web(request):
    """No recibe usuario, contraseña, refresh ni URL. La identidad proviene del JWT."""
    usuario = request.user
    if not usuario.is_active or not perfil_de(usuario):
        return Response({"detail": "Tu cuenta no tiene acceso al sistema."}, status=403)
    vencimiento = datetime.fromtimestamp(int(request.auth["exp"]), tz=dt_timezone.utc)
    if vencimiento <= timezone.now():
        return Response({"detail": "Sesión expirada."}, status=401)
    # Django regenera la sesión y el CSRF; el middleware de contraseña temporal
    # sigue aplicándose a todas las páginas web, sin excepciones nuevas.
    http_request = request._request
    login(http_request, usuario, backend=settings.AUTHENTICATION_BACKENDS[0])
    http_request.session.set_expiry(vencimiento)
    get_token(http_request)
    response = Response(status=204)
    response["Cache-Control"] = "no-store, private"
    return response
