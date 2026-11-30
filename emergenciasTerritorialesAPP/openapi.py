"""Ejemplos de errores para Swagger (emergencias y reportes ciudadanos)."""

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiExample, OpenApiResponse


# drf-spectacular solo muestra ejemplos en las respuestas que declaran un
# cuerpo; las respuestas de error compartidas (apiAPP) solo tienen texto.

def con_cuerpo(respuesta):
    """La misma respuesta de error, declarando que devuelve un objeto JSON."""
    return OpenApiResponse(
        response=OpenApiTypes.OBJECT, description=respuesta.description
    )


def ejemplo_error(nombre, codigo, cuerpo):
    """Ejemplo JSON de la respuesta de error con ese código HTTP."""
    return OpenApiExample(
        nombre, value=cuerpo, response_only=True, status_codes=[str(codigo)]
    )
