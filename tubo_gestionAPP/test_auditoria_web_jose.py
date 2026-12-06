"""
Pruebas de visualización de auditoría EVA 4.

Autor: José Ignacio Villalobos.
"""

from django.test import TestCase
from django.urls import reverse

from delegacionesAPP.models import Delegacion, Servicio

from seguridadAPP.perfiles import (
    ADMINISTRADOR,
    ADMINISTRATIVO,
    SUPERVISOR,
)

from seguridadAPP.roles import sincronizar_roles

from .models import Compromiso

from .transacciones import (
    asignar_compromiso,
    corregir_asignacion,
)

from .tests import crear_usuario


class PruebasAuditoriaWebJose(TestCase):

    @classmethod
    def setUpTestData(cls):

        sincronizar_roles()

        cls.centro = Delegacion.objects.create(
            nombre="Delegacion Centro",
            direccion="Direccion Centro",
            encargado="Encargado Centro",
            email="centro.auditoria@example.com",
            telefono="51 2 000 000",
            celular="+56 9 1111 1111",
        )

        cls.rural = Delegacion.objects.create(
            nombre="Delegacion Rural",
            direccion="Direccion Rural",
            encargado="Encargado Rural",
            email="rural.auditoria@example.com",
            telefono="51 2 000 001",
            celular="+56 9 2222 2222",
        )

        cls.servicio = Servicio.objects.create(
            nombre="Aseo",
            delegacion=cls.centro,
        )

        cls.admin = crear_usuario(
            "13.333.333-3",
            "admin.auditoria@example.com",
            ADMINISTRADOR,
        )

        cls.supervisor = crear_usuario(
            "14.444.444-4",
            "supervisor.auditoria@example.com",
            SUPERVISOR,
            delegacion=cls.centro,
        )

        cls.funcionario = crear_usuario(
            "15.555.555-5",
            "funcionario.auditoria@example.com",
            ADMINISTRATIVO,
            delegacion=cls.centro,
        )

        cls.supervisor_rural = crear_usuario(
            "16.666.666-6",
            "supervisor.rural@example.com",
            SUPERVISOR,
            delegacion=cls.rural,
        )

        cls.compromiso = Compromiso.objects.create(
            tarea="Mejoramiento de luminarias",
            creado_por=cls.admin,
        )

        cls.asignacion, _ = asignar_compromiso(
            cls.admin,
            cls.compromiso.pk,
            cls.centro.pk,
            cls.servicio.pk,
            "Observación histórica reservada",
        )

        corregir_asignacion(
            cls.admin,
            cls.asignacion.pk,
            "Observación vigente",
        )

    def setUp(self):

        self.url = reverse(
            "compromiso_historial",
            args=[self.compromiso.pk],
        )

    def test_CP_JOS_028_administrador_visualiza_auditoria(self):
        """
        CP-JOS-028:
        El administrador consulta el historial,
        incluyendo los valores anteriores y corregidos.
        """

        self.client.force_login(self.admin)

        respuesta = self.client.get(self.url)

        self.assertEqual(respuesta.status_code, 200)

        self.assertContains(
            respuesta,
            "Trazabilidad de creación",
        )

        self.assertContains(
            respuesta,
            "Auditoría de correcciones",
        )

        self.assertContains(
            respuesta,
            "Observación histórica reservada",
        )

        self.assertContains(
            respuesta,
            "Observación vigente",
        )

        self.assertEqual(
            len(respuesta.context["correcciones"]),
            1,
        )

    def test_CP_JOS_029_supervisor_conserva_historial(self):
        """
        CP-JOS-029:
        El supervisor conserva acceso al historial habitual
        sin recibir los valores reservados de auditoría.
        """

        self.client.force_login(self.supervisor)

        respuesta = self.client.get(self.url)

        self.assertEqual(respuesta.status_code, 200)

        self.assertContains(
            respuesta,
            "Historial de asignaciones",
        )

        self.assertContains(
            respuesta,
            "Observación vigente",
        )

        self.assertNotContains(
            respuesta,
            "Auditoría de correcciones",
        )

        self.assertNotContains(
            respuesta,
            "Observación histórica reservada",
        )

        self.assertFalse(
            respuesta.context["correcciones"].exists()
        )

    def test_CP_JOS_030_funcionario_sin_auditoria_reservada(self):
        """
        CP-JOS-030:
        El funcionario consulta su compromiso,
        pero no los valores históricos reservados.
        """

        self.client.force_login(self.funcionario)

        respuesta = self.client.get(self.url)

        self.assertEqual(respuesta.status_code, 200)

        self.assertContains(
            respuesta,
            "Historial de avances",
        )

        self.assertNotContains(
            respuesta,
            "Auditoría de correcciones",
        )

        self.assertNotContains(
            respuesta,
            "Observación histórica reservada",
        )

    def test_CP_JOS_031_bloqueo_otra_delegacion(self):
        """
        CP-JOS-031:
        Un supervisor de otra delegación no puede
        consultar directamente el historial ajeno.
        """

        self.client.force_login(
            self.supervisor_rural
        )

        respuesta = self.client.get(self.url)

        self.assertEqual(
            respuesta.status_code,
            403,
        )

    def test_CP_JOS_032_datos_historicos_desconocidos(self):
        """
        CP-JOS-032:
        El historial distingue los compromisos anteriores
        cuya fecha y autor no pueden identificarse.
        """

        Compromiso.objects.filter(
            pk=self.compromiso.pk
        ).update(
            creado_por=None,
            fecha_creacion=None,
        )

        self.client.force_login(self.admin)

        respuesta = self.client.get(self.url)

        self.assertEqual(respuesta.status_code, 200)

        self.assertContains(
            respuesta,
            "Autor histórico no identificado",
        )

        self.assertContains(
            respuesta,
            "Fecha histórica no disponible",
        )

    def test_CP_JOS_033_escapar_html_en_auditoria(self):
        """
        CP-JOS-033:
        El contenido histórico se muestra como texto,
        sin interpretar etiquetas HTML introducidas por usuarios.
        """

        corregir_asignacion(
            self.admin,
            self.asignacion.pk,
            "<script>alert(123)</script>",
        )

        self.client.force_login(self.admin)

        respuesta = self.client.get(self.url)

        self.assertEqual(respuesta.status_code, 200)

        self.assertNotContains(
            respuesta,
            "<script>alert(123)</script>",
        )

        self.assertContains(
            respuesta,
            "&lt;script&gt;alert(123)&lt;/script&gt;",
        )