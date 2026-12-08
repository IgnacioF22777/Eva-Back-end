from .models import CambioCompromiso


def estado_compromiso(compromiso):
    """Captura los campos de edicion directa."""
    return {
        "tarea": compromiso.tarea,
        "activo": compromiso.activo,
    }


def registrar_cambio_compromiso(usuario, compromiso, antes):
    """Registra cambios reales dentro de la transaccion."""
    despues = estado_compromiso(compromiso)

    if antes == despues:
        return None

    return CambioCompromiso.objects.create(
        compromiso=compromiso,
        compromiso_pk=compromiso.pk,
        usuario=usuario,
        antes=antes,
        despues=despues,
    )
