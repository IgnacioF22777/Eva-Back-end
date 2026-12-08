"""
Pruebas de auditoría de compromisos EVA 4.

Autor: José Ignacio Villalobos.

Valida la conservación de valores anteriores,
la identificación del autor y la atomicidad.
"""

from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.utils import timezone

from rest_framework.test import APITestCase

from delegacionesAPP.models import Delegacion, Servicio

from seguridadAPP.perfiles import (
    ADMINISTRADOR,
    SUPERVISOR,
)

from seguridadAPP.roles import sincronizar_roles

from .models import (
    Compromiso,
    CorreccionHistorial,
)

from .transacciones import (
    asignar_compromiso,
    corregir_asignacion,
    corregir_avance,
    registrar_avance,
)

from .tests import crear_usuario


class PruebasHistorialJose(APITestCase):

    @classmethod
    def setUpTestData(cls):

        sincronizar_roles()

        cls.centro = Delegacion.objects.create(
            nombre="Delegacion Centro",
            direccion="Direccion Centro",
            encargado="Encargado Centro",
            email="centro.historial@example.com",
            telefono="51 2 000 000",
            celular="+56 9 1111 1111",
        )

        cls.rural = Delegacion.objects.create(
            nombre="Delegacion Rural",
            direccion="Direccion Rural",
            encargado="Encargado Rural",
            email="rural.historial@example.com",
            telefono="51 2 000 001",
            celular="+56 9 2222 2222",
        )

        cls.servicio = Servicio.objects.create(
            delegacion=cls.centro,
            nombre="Aseo",
        )

        cls.admin = crear_usuario(
            "13.333.333-3",
            "admin.historial@example.com",
            ADMINISTRADOR,
        )

        cls.supervisor_rural = crear_usuario(
            "14.444.444-4",
            "supervisor.historial@example.com",
            SUPERVISOR,
            delegacion=cls.rural,
        )

        cls.compromiso = Compromiso.objects.create(
            tarea="Mejorar luminarias del sector",
            creado_por=cls.admin,
        )

        cls.asignacion, _ = asignar_compromiso(
            cls.admin,
            cls.compromiso.pk,
            cls.centro.pk,
            cls.servicio.pk,
            "Observación original",
        )

        cls.avance, _ = registrar_avance(
            cls.admin,
            cls.compromiso.pk,
            60,
            "Acta original",
            "Avance inicial",
        )

    def setUp(self):

        self.client.force_authenticate(
            user=self.admin
        )

    def test_CP_JOS_021_auditoria_asignacion(self):
        """
        CP-JOS-021:
        Corregir una asignación conserva su observación
        anterior y registra al autor de la modificación.
        """

        antes = timezone.now()

        respuesta = self.client.patch(
            f"/api/asignaciones/{self.asignacion.pk}/",
            {
                "observacion": "Observación corregida",
            },
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            200,
        )

        correccion = CorreccionHistorial.objects.get(
            asignacion=self.asignacion,
        )

        self.assertEqual(
            correccion.usuario_id,
            self.admin.pk,
        )

        self.assertIsNone(
            correccion.avance_id
        )

        self.assertEqual(
            correccion.antes,
            {"observacion": "Observación original"},
        )

        self.assertEqual(
            correccion.despues,
            {"observacion": "Observación corregida"},
        )

        self.assertGreaterEqual(
            correccion.fecha,
            antes,
        )

        self.asignacion.refresh_from_db()

        self.assertEqual(
            self.asignacion.observacion,
            "Observación corregida",
        )

    def test_CP_JOS_022_auditoria_avance(self):
        """
        CP-JOS-022:
        Corregir evidencia y observación conserva
        los valores originales sin cambiar el porcentaje.
        """

        respuesta = self.client.patch(
            f"/api/avances/{self.avance.pk}/",
            {
                "evidencia": "Acta corregida",
                "observacion": "Avance actualizado",
            },
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            200,
        )

        correccion = CorreccionHistorial.objects.get(
            avance=self.avance,
        )

        self.assertEqual(
            correccion.usuario_id,
            self.admin.pk,
        )

        self.assertIsNone(
            correccion.asignacion_id
        )

        self.assertEqual(
            correccion.antes,
            {
                "evidencia": "Acta original",
                "observacion": "Avance inicial",
            },
        )

        self.assertEqual(
            correccion.despues,
            {
                "evidencia": "Acta corregida",
                "observacion": "Avance actualizado",
            },
        )

        self.avance.refresh_from_db()
        self.compromiso.refresh_from_db()

        self.assertEqual(
            self.avance.porcentaje_avance,
            60,
        )

        self.assertEqual(
            self.compromiso.cumplimiento,
            60,
        )

        self.assertEqual(
            self.compromiso.estado,
            "amarillo",
        )

    def test_CP_JOS_023_conservar_multiples_correcciones(self):
        """
        CP-JOS-023:
        Las correcciones sucesivas no eliminan
        ni sobrescriben el historial anterior.
        """

        corregir_asignacion(
            self.admin,
            self.asignacion.pk,
            "Primera corrección",
        )

        corregir_asignacion(
            self.admin,
            self.asignacion.pk,
            "Segunda corrección",
        )

        historial = list(
            CorreccionHistorial.objects.filter(
                asignacion=self.asignacion,
            ).order_by("fecha", "pk")
        )

        self.assertEqual(
            len(historial),
            2,
        )

        self.assertEqual(
            historial[0].antes["observacion"],
            "Observación original",
        )

        self.assertEqual(
            historial[0].despues["observacion"],
            "Primera corrección",
        )

        self.assertEqual(
            historial[1].antes["observacion"],
            "Primera corrección",
        )

        self.assertEqual(
            historial[1].despues["observacion"],
            "Segunda corrección",
        )

    def test_CP_JOS_024_no_registrar_cambios_identicos(self):
        """
        CP-JOS-024:
        Guardar valores idénticos no genera
        registros de auditoría innecesarios.
        """

        corregir_asignacion(
            self.admin,
            self.asignacion.pk,
            "Observación original",
        )

        corregir_avance(
            self.admin,
            self.avance.pk,
            evidencia="Acta original",
            observacion="Avance inicial",
        )

        self.assertFalse(
            CorreccionHistorial.objects.exists()
        )

    def test_CP_JOS_025_atomicidad_auditoria(self):
        """
        CP-JOS-025:
        Si falla la auditoría, se revierte
        la corrección y se conservan los valores originales.
        """

        with patch(
            "tubo_gestionAPP.transacciones."
            "CorreccionHistorial.objects.create",
            side_effect=RuntimeError(
                "Fallo simulado de auditoría"
            ),
        ):

            with self.assertRaises(RuntimeError):

                corregir_avance(
                    self.admin,
                    self.avance.pk,
                    evidencia="Evidencia nueva",
                    observacion="Observación nueva",
                )

        self.avance.refresh_from_db()

        self.assertEqual(
            self.avance.evidencia,
            "Acta original",
        )

        self.assertEqual(
            self.avance.observacion,
            "Avance inicial",
        )

        self.assertFalse(
            CorreccionHistorial.objects.exists()
        )

    def test_CP_JOS_026_bloqueo_otra_delegacion(self):
        """
        CP-JOS-026:
        Un supervisor de otra delegación
        no puede corregir una asignación ajena.
        """

        self.client.force_authenticate(
            user=self.supervisor_rural
        )

        respuesta = self.client.patch(
            f"/api/asignaciones/{self.asignacion.pk}/",
            {
                "observacion": "Modificación no autorizada",
            },
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            403,
        )

        self.asignacion.refresh_from_db()

        self.assertEqual(
            self.asignacion.observacion,
            "Observación original",
        )

        self.assertFalse(
            CorreccionHistorial.objects.exists()
        )

    def test_CP_JOS_027_correccion_invalida_sin_auditoria(self):
        """
        CP-JOS-027:
        Una corrección inválida no modifica
        el avance ni genera registros de auditoría.
        """

        with self.assertRaises(ValidationError):

            corregir_avance(
                self.admin,
                self.avance.pk,
                evidencia="",
            )

        self.avance.refresh_from_db()

        self.assertEqual(
            self.avance.evidencia,
            "Acta original",
        )

        self.assertFalse(
            CorreccionHistorial.objects.exists()
        )