"""
Pruebas de trazabilidad de compromisos EVA 4.

Autor: José Ignacio Villalobos.
"""

from django.contrib.admin import AdminSite
from django.contrib.auth import get_user_model
from django.test import RequestFactory
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APITestCase

from seguridadAPP.perfiles import ADMINISTRADOR
from seguridadAPP.roles import sincronizar_roles

from .admin import CompromisoAdmin
from .models import Compromiso
from .tests import crear_usuario


class PruebasTrazabilidadJose(APITestCase):

    @classmethod
    def setUpTestData(cls):

        sincronizar_roles()

        cls.admin = crear_usuario(
            "13.333.333-3",
            "admin.trazabilidad@example.com",
            ADMINISTRADOR,
        )

        cls.otro_usuario = (
            get_user_model().objects.create_user(
                username="usuario_trazabilidad",
            )
        )

    def test_CP_JOS_016_creacion_web_registra_autor(self):
        """
        CP-JOS-016:
        La creación web registra al usuario autenticado
        y la fecha de creación.
        """

        self.client.force_login(self.admin)

        antes = timezone.now()

        respuesta = self.client.post(
            reverse("compromiso_crear"),
            {
                "tarea": "Mejorar luminarias",
                "creado_por": self.otro_usuario.pk,
            },
        )

        self.assertEqual(
            respuesta.status_code,
            302,
        )

        compromiso = Compromiso.objects.get(
            tarea="Mejorar luminarias"
        )

        self.assertEqual(
            compromiso.creado_por_id,
            self.admin.pk,
        )

        self.assertIsNotNone(
            compromiso.fecha_creacion
        )

        self.assertGreaterEqual(
            compromiso.fecha_creacion,
            antes,
        )

        self.assertLessEqual(
            compromiso.fecha_creacion,
            timezone.now(),
        )

    def test_CP_JOS_017_creacion_api_registra_autor(self):
        """
        CP-JOS-017:
        La API registra al usuario autenticado e ignora
        los intentos de atribuir la creación a otra persona.
        """

        self.client.force_authenticate(
            user=self.admin
        )

        antes = timezone.now()

        respuesta = self.client.post(
            "/api/compromisos/",
            {
                "tarea": "Reparar plaza municipal",
                "creado_por": self.otro_usuario.pk,
                "fecha_creacion": "2020-01-01T00:00:00Z",
            },
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            201,
        )

        compromiso = Compromiso.objects.get(
            pk=respuesta.data["id"]
        )

        self.assertEqual(
            compromiso.creado_por_id,
            self.admin.pk,
        )

        self.assertGreaterEqual(
            compromiso.fecha_creacion,
            antes,
        )

        self.assertLessEqual(
            compromiso.fecha_creacion,
            timezone.now(),
        )

        self.assertEqual(
            compromiso.cumplimiento,
            0,
        )

        self.assertEqual(
            compromiso.estado,
            "rojo",
        )

    def test_CP_JOS_018_edicion_conserva_trazabilidad(self):
        """
        CP-JOS-018:
        Modificar un compromiso no cambia su autor
        original ni su fecha de creación.
        """

        compromiso = Compromiso.objects.create(
            tarea="Tarea inicial",
            creado_por=self.otro_usuario,
        )

        fecha_original = compromiso.fecha_creacion

        self.client.force_authenticate(
            user=self.admin
        )

        respuesta = self.client.patch(
            f"/api/compromisos/{compromiso.pk}/",
            {
                "tarea": "Tarea actualizada",
                "creado_por": self.admin.pk,
                "fecha_creacion": "2020-01-01T00:00:00Z",
            },
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            200,
        )

        compromiso.refresh_from_db()

        self.assertEqual(
            compromiso.tarea,
            "Tarea actualizada",
        )

        self.assertEqual(
            compromiso.creado_por_id,
            self.otro_usuario.pk,
        )

        self.assertEqual(
            compromiso.fecha_creacion,
            fecha_original,
        )

    def test_CP_JOS_019_registro_historico_sin_autor(self):
        """
        CP-JOS-019:
        Editar un registro histórico sin autor conocido
        no genera información de creación falsa.
        """

        compromiso = Compromiso.objects.create(
            tarea="Compromiso historico",
        )

        # Representa un registro anterior a la migración.
        Compromiso.objects.filter(
            pk=compromiso.pk
        ).update(
            creado_por=None,
            fecha_creacion=None,
        )

        self.client.force_authenticate(
            user=self.admin
        )

        respuesta = self.client.patch(
            f"/api/compromisos/{compromiso.pk}/",
            {
                "tarea": "Compromiso historico actualizado",
            },
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            200,
        )

        compromiso.refresh_from_db()

        self.assertIsNone(
            compromiso.creado_por_id
        )

        self.assertIsNone(
            compromiso.fecha_creacion
        )

    def test_CP_JOS_020_creacion_admin_django(self):
        """
        CP-JOS-020:
        El administrador de Django también registra
        al usuario responsable de la creación.
        """

        request = RequestFactory().post("/admin/")

        request.user = self.admin

        compromiso = Compromiso(
            tarea="Compromiso desde administracion"
        )

        administrador = CompromisoAdmin(
            Compromiso,
            AdminSite(),
        )

        administrador.save_model(
            request,
            compromiso,
            form=None,
            change=False,
        )

        compromiso.refresh_from_db()

        self.assertEqual(
            compromiso.creado_por_id,
            self.admin.pk,
        )

        self.assertIsNotNone(
            compromiso.fecha_creacion
        )