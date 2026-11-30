"""Ajustes al esquema OpenAPI que genera drf-spectacular."""


# ============================================================
# RESPUESTA 401 EN LOS ENDPOINTS PROTEGIDOS
# ============================================================
# Toda ruta protegida con JWT puede responder 401 (sin token, token
# inválido o expirado), pero drf-spectacular no lo agrega por su cuenta.
# Este hook lo documenta en cada operación que exige jwtAuth, para que
# Swagger muestre todas las respuestas posibles. Las rutas públicas
# (obtener y renovar el token) no llevan seguridad y conservan las suyas.

RESPUESTA_401 = {
    "description": "Sin token, o con un token inválido, expirado o revocado.",
    "content": {
        "application/json": {
            "schema": {
                "type": "object",
                "properties": {"detail": {"type": "string"}},
            },
            "example": {
                "detail": "Las credenciales de autenticación no se proveyeron."
            },
        }
    },
}


def exige_jwt(operacion):
    seguridad = operacion.get("security") or []
    return any("jwtAuth" in requisito for requisito in seguridad)


def agregar_respuesta_401(result, generator, request, public):
    """POSTPROCESSING_HOOK de drf-spectacular."""
    for operaciones in result.get("paths", {}).values():
        for operacion in operaciones.values():
            if isinstance(operacion, dict) and exige_jwt(operacion):
                operacion.setdefault("responses", {}).setdefault(
                    "401", RESPUESTA_401
                )

    return result
