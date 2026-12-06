"""
API de auditoría de compromisos.

EVA 4 - José Ignacio Villalobos.

Consulta protegida de la trazabilidad de creación
y las correcciones de asignaciones y avances.
"""

from django.db.models import Q

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema

from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apiAPP.permisos import exigir_permiso, obtener_o_404

from .ambito import es_global
from .models import CambioCompromiso, Compromiso, CorreccionHistorial


class CorreccionHistorialSerializer(serializers.ModelSerializer):

    corregido_por = serializers.SerializerMethodField()

    class Meta:

        model = CorreccionHistorial

        fields = [
            "id",
            "asignacion",
            "avance",
            "corregido_por",
            "fecha",
            "antes",
            "despues",
        ]

        read_only_fields = fields

    def get_corregido_por(self, correccion) -> str:

        usuario = correccion.usuario

        return usuario.get_full_name() or usuario.username


class CambioCompromisoSerializer(serializers.ModelSerializer):

    modificado_por = serializers.SerializerMethodField()

    class Meta:
        model = CambioCompromiso

        fields = [
            "id",
            "modificado_por",
            "fecha",
            "antes",
            "despues",
        ]

        read_only_fields = fields

    def get_modificado_por(self, cambio) -> str:
        usuario = cambio.usuario
        return usuario.get_full_name() or usuario.username


class AuditoriaCompromisoSerializer(serializers.Serializer):

    compromiso = serializers.IntegerField(
        read_only=True
    )

    creado_por = serializers.CharField(
        read_only=True,
        allow_null=True,
    )

    fecha_creacion = serializers.DateTimeField(
        read_only=True,
        allow_null=True,
    )

    correcciones = CorreccionHistorialSerializer(
        many=True,
        read_only=True,
    )


    cambios_directos = CambioCompromisoSerializer(
        many=True,
        read_only=True,
    )


@extend_schema(
    tags=["Compromisos"],
    summary="Consultar auditoría del compromiso",
    description=(
        "Consulta exclusiva para administradores autorizados. "
        "Devuelve el autor y la fecha de creación, junto con "
        "las correcciones de asignaciones y avances. "
        "Los datos históricos desconocidos se devuelven como null."
    ),
    responses={
        200: AuditoriaCompromisoSerializer,
        401: OpenApiTypes.OBJECT,
        403: OpenApiTypes.OBJECT,
        404: OpenApiTypes.OBJECT,
    },
)
@api_view(["GET"])
def compromiso_auditoria_api(request, pk):

    exigir_permiso(request, Compromiso, "view")

    if not es_global(request.user):

        raise PermissionDenied(
            "La auditoría está reservada para administradores."
        )

    compromiso = obtener_o_404(
        Compromiso.objects.select_related(
            "creado_por"
        ),
        pk,
        "Compromiso no encontrado.",
    )

    correcciones = CorreccionHistorial.objects.filter(
        Q(asignacion__compromiso_id=compromiso.pk)
        | Q(avance__compromiso_id=compromiso.pk)
    ).select_related(
        "usuario"
    ).order_by(
        "-fecha",
        "-pk",
    )

    autor = None

    if compromiso.creado_por is not None:

        usuario = compromiso.creado_por

        autor = (
            usuario.get_full_name()
            or usuario.username
        )

    cambios_directos = compromiso.cambios_directos.select_related(
        "usuario"
    ).order_by("-fecha", "-pk")

    datos = {
        "compromiso": compromiso.pk,
        "creado_por": autor,
        "fecha_creacion": compromiso.fecha_creacion,
        "correcciones": correcciones,
        "cambios_directos": cambios_directos,
    }

    serializer = AuditoriaCompromisoSerializer(
        datos
    )

    respuesta = Response(serializer.data)

    respuesta["Cache-Control"] = "private, no-store"

    return respuesta
