from django.http import FileResponse

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema

from rest_framework.decorators import api_view
from rest_framework.exceptions import NotFound

from apiAPP.permisos import exigir_permiso, obtener_o_404

from .ambito import verificar_acceso_compromiso
from .models import AdjuntoAvance, RegistroAvance


# ============================================================
# EVA 4 - DESCARGA PROTEGIDA DE EVIDENCIAS
# Integración de la aplicación Android con el SGR.
# ============================================================


@extend_schema(
    tags=["Avances (transacción T2)"],
    summary="Descargar evidencia de un avance",
    description=(
        "Descarga protegida mediante autenticación JWT o sesión. "
        "El usuario debe tener permiso para consultar avances "
        "y pertenecer al ámbito autorizado del compromiso."
    ),
    responses={
        200: OpenApiTypes.BINARY,
        401: OpenApiTypes.OBJECT,
        403: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT,
    },
)
@api_view(["GET"])
def adjunto_descargar_api(request, pk):
    """
    Permite descargar evidencias desde Android sin necesitar
    una sesión iniciada en el navegador.

    Conserva los permisos y restricciones territoriales
    existentes en el sistema web.
    """

    exigir_permiso(request, RegistroAvance, "view")

    adjunto = obtener_o_404(
        AdjuntoAvance.objects.select_related(
            "registro__compromiso"
        ),
        pk,
        "El archivo adjunto no existe.",
    )

    verificar_acceso_compromiso(
        request.user,
        adjunto.registro.compromiso,
    )

    try:
        archivo = adjunto.archivo.open("rb")

    except (FileNotFoundError, OSError):
        raise NotFound(
            "El archivo ya no se encuentra en el servidor."
        )

    respuesta = FileResponse(
        archivo,
        as_attachment=True,
        filename=adjunto.nombre_original,
        content_type="application/octet-stream",
    )

    respuesta["X-Content-Type-Options"] = "nosniff"

    respuesta["Cache-Control"] = (
        "private, no-store"
    )

    return respuesta