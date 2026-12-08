from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from . import views
from .sesion_web import abrir_sesion_web


# ============================================================
# RUTAS DE LA API RESTFUL (todas bajo /api/)
# ============================================================
# Cada recurso tiene una ruta de colección (listar y crear) y una de
# detalle (consultar, modificar y eliminar de la base con DELETE), más
# las acciones /desactivar/ (baja lógica) y /reactivar/.

urlpatterns = [
    # Autenticación JWT
    path("token/", views.ObtenerTokenView.as_view(), name="api_token"),
    path(
        "token/refresh/",
        views.RenovarTokenView.as_view(),
        name="api_token_refresh",
    ),
    path("yo/", views.usuario_actual, name="api_usuario_actual"),
    path("sesion-web/", abrir_sesion_web, name="api_sesion_web"),

    # Delegaciones
    path(
        "delegaciones/",
        views.delegacion_lista,
        name="api_delegacion_lista",
    ),
    path(
        "delegaciones/<int:pk>/",
        views.delegacion_detalle,
        name="api_delegacion_detalle",
    ),
    path(
        "delegaciones/<int:pk>/desactivar/",
        views.delegacion_desactivar,
        name="api_delegacion_desactivar",
    ),
    path(
        "delegaciones/<int:pk>/reactivar/",
        views.delegacion_reactivar,
        name="api_delegacion_reactivar",
    ),

    # Servicios
    path("servicios/", views.servicio_lista, name="api_servicio_lista"),
    path(
        "servicios/<int:pk>/",
        views.servicio_detalle,
        name="api_servicio_detalle",
    ),
    path(
        "servicios/<int:pk>/desactivar/",
        views.servicio_desactivar,
        name="api_servicio_desactivar",
    ),
    path(
        "servicios/<int:pk>/reactivar/",
        views.servicio_reactivar,
        name="api_servicio_reactivar",
    ),

    # Compromisos del Tubo de Gestión
    path(
        "compromisos/",
        views.compromiso_lista,
        name="api_compromiso_lista",
    ),
    path(
        "compromisos/<int:pk>/",
        views.compromiso_detalle,
        name="api_compromiso_detalle",
    ),
    path(
        "compromisos/<int:pk>/desactivar/",
        views.compromiso_desactivar,
        name="api_compromiso_desactivar",
    ),
    path(
        "compromisos/<int:pk>/reactivar/",
        views.compromiso_reactivar,
        name="api_compromiso_reactivar",
    ),

    # Catálogo de actividades
    path("catalogo/", views.catalogo_lista, name="api_catalogo_lista"),
    path(
        "catalogo/<int:pk>/",
        views.catalogo_detalle,
        name="api_catalogo_detalle",
    ),
    path(
        "catalogo/<int:pk>/desactivar/",
        views.catalogo_desactivar,
        name="api_catalogo_desactivar",
    ),
    path(
        "catalogo/<int:pk>/reactivar/",
        views.catalogo_reactivar,
        name="api_catalogo_reactivar",
    ),

    # Períodos de medición
    path("periodos/", views.periodo_lista, name="api_periodo_lista"),
    path(
        "periodos/<int:pk>/",
        views.periodo_detalle,
        name="api_periodo_detalle",
    ),

    # Metas
    path("metas/", views.meta_lista, name="api_meta_lista"),
    path("metas/<int:pk>/", views.meta_detalle, name="api_meta_detalle"),
    path(
        "metas/<int:pk>/desactivar/",
        views.meta_desactivar,
        name="api_meta_desactivar",
    ),
    path(
        "metas/<int:pk>/reactivar/",
        views.meta_reactivar,
        name="api_meta_reactivar",
    ),

    # Transacción T2: registro de avance de compromisos
    path("", include("tubo_gestionAPP.api_urls")),

    # Emergencias territoriales y reportes ciudadanos: las rutas viven en
    # sus propias apps (mantenedores y transacción de derivación).
    path("", include("emergenciasTerritorialesAPP.api_urls")),
    path("", include("reportesCiudadanosAPP.api_urls")),

    # Documentación OpenAPI
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "swagger/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
    path(
        "redoc/",
        SpectacularRedocView.as_view(url_name="schema"),
        name="redoc",
    ),
]
