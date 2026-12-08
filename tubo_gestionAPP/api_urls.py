from django.urls import path

from . import api_asignaciones, api_avances, api_adjuntos
from . import api_auditoria


# Rutas de la API de las transacciones T1 y T2 (se incluyen bajo /api/
# desde apiAPP/urls.py).
urlpatterns = [
    path(
        "asignaciones/",
        api_asignaciones.asignacion_lista,
        name="api_asignacion_lista",
    ),
    path(
        "asignaciones/<int:pk>/",
        api_asignaciones.asignacion_detalle,
        name="api_asignacion_detalle",
    ),
    path("avances/", api_avances.avance_lista, name="api_avance_lista"),
    path("avances/<int:pk>/", api_avances.avance_detalle, name="api_avance_detalle"),
    path(
        "adjuntos/<int:pk>/descargar/",
        api_adjuntos.adjunto_descargar_api,
        name="api_adjunto_descargar",
    ),
    path(
        "compromisos/<int:pk>/auditoria/",
        api_auditoria.compromiso_auditoria_api,
        name="api_compromiso_auditoria",
    ),
]
