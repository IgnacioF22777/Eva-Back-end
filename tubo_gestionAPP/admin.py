from django.contrib import admin
from .models import Compromiso

@admin.register(Compromiso)
class CompromisoAdmin(admin.ModelAdmin):

    def save_model(self, request, obj, form, change):
        if not change:
            obj.creado_por = request.user

        super().save_model(request, obj, form, change)
