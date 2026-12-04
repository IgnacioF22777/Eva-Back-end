"""
Da de baja (baja lógica, sin borrar) los registros de prueba que quedaron
visibles en producción.

    python manage.py limpiar_datos_prueba --dry-run
    python manage.py limpiar_datos_prueba

Detecta:

- delegaciones creadas desde Swagger con los valores de ejemplo («string»):
  se dan de baja junto con sus servicios;
- cargos de prueba (nombre con «prueba», «test» o «string»): se dan de baja y
  se quitan de los perfiles que los tenían asignados.

No borra nada: todo queda como inactivo y se puede reactivar desde las
pantallas de mantención. Se ejecuta en una sola transacción.
"""

import re

from django.core.management.base import BaseCommand
from django.db import transaction

from delegacionesAPP.models import Delegacion
from seguridadAPP.models import Cargo, PerfilUsuario

# Valores de ejemplo de Swagger y textos de prueba evidentes.
PATRON_PRUEBA = re.compile(r"^\s*(string|test|prueba)\s*$|\bprueba\b", re.IGNORECASE)


def es_de_prueba(texto):
    return bool(PATRON_PRUEBA.search(texto or ""))


class Command(BaseCommand):
    help = "Da de baja (sin borrar) delegaciones y cargos de prueba."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run", action="store_true", help="Muestra lo que haría sin guardar cambios."
        )

    def handle(self, *args, **opciones):
        simulacion = opciones["dry_run"]
        cambios = []

        with transaction.atomic():
            for delegacion in Delegacion.objects.filter(activo=True):
                if not es_de_prueba(delegacion.nombre):
                    continue
                servicios = delegacion.servicios.filter(activo=True)
                cambios.append(
                    f"Delegación «{delegacion.nombre}» (id {delegacion.pk}) y "
                    f"{servicios.count()} servicio(s): baja lógica."
                )
                servicios.update(activo=False)
                delegacion.activo = False
                delegacion.save(update_fields=["activo"])

            for cargo in Cargo.objects.filter(activo=True):
                if not es_de_prueba(cargo.nombre):
                    continue
                perfiles = PerfilUsuario.objects.filter(cargo=cargo)
                cambios.append(
                    f"Cargo «{cargo.nombre}» (id {cargo.pk}): baja lógica; se quita de "
                    f"{perfiles.count()} perfil(es)."
                )
                perfiles.update(cargo=None)
                cargo.activo = False
                cargo.save(update_fields=["activo"])

            if simulacion:
                transaction.set_rollback(True)

        if not cambios:
            self.stdout.write("No se encontraron datos de prueba activos.")
            return
        for linea in cambios:
            self.stdout.write(f"- {linea}")
        if simulacion:
            self.stdout.write(self.style.WARNING("Simulación: no se guardó ningún cambio."))
        else:
            self.stdout.write(self.style.SUCCESS(f"{len(cambios)} registro(s) de prueba dados de baja."))
