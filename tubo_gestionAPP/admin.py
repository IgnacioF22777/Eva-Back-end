from django.contrib import admin
from django.db import transaction
from .auditoria import (
    estado_compromiso,
    registrar_cambio_compromiso,
)
from .models import Compromiso

@admin.register(Compromiso)
class CompromisoAdmin(admin.ModelAdmin):

    @transaction.atomic
    def save_model(self, request, obj, form, change):
        antes = None

        if not change:
            obj.creado_por = request.user
        else:
            original = Compromiso.objects.select_for_update().get(
                pk=obj.pk
            )
            antes = estado_compromiso(original)

        super().save_model(request, obj, form, change)

        if antes is not None:
            registrar_cambio_compromiso(
                request.user, obj, antes
            )
