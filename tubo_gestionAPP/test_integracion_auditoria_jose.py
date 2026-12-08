"""
Pruebas de integración de auditoría EVA 4.

Autor: José Ignacio Villalobos.
"""

from django.contrib.admin import AdminSite
from django.test import RequestFactory
from django.urls import reverse

from rest_framework.test import APITestCase

from delegacionesAPP.models import Delegacion

from seguridadAPP.perfiles import (
    ADMINISTRADOR,
    ADMINISTRATIVO,
    SUPERVISOR,
)

from seguridadAPP.roles import sincronizar_roles

from .admin import CompromisoAdmin
from .models import CambioCompromiso, Compromiso
from .tests import CLAVE, crear_usuario


class PruebasIntegracionAuditoriaJose(APITestCase):

    @classmethod
    def setUpTestData(cls):

        sincronizar_roles()

        cls.centro = Delegacion.objects.create(
            nombre="Delegacion Centro",
            direccion="Direccion Centro",
            encargado="Encargado Centro",
            email="centro.integracion@example.com",
            telefono="51 2 000 000",
            celular="+56 9 1111 1111",
        )

        cls.admin = crear_usuario(
            "13.333.333-3",
            "admin.integracion@example.com",
            ADMINISTRADOR,
        )

        cls.supervisor = crear_usuario(
            "14.444.444-4",
            "supervisor.integracion@example.com",
            SUPERVISOR,
            delegacion=cls.centro,
        )

        cls.funcionario = crear_usuario(
            "15.555.555-5",
            "funcionario.integracion@example.com",
            ADMINISTRATIVO,
            delegacion=cls.centro,
        )

        cls.compromiso = Compromiso.objects.create(
            tarea="Tarea histórica reservada",
            delegacion=cls.centro,
            creado_por=cls.admin,
        )

    def setUp(self):

        self.url = (
            f"/api/compromisos/{self.compromiso.pk}/"
        )

        self.url_auditoria = reverse(
            "api_compromiso_auditoria",
            args=[self.compromiso.pk],
        )

        self.url_web = reverse(
            "compromiso_historial",
            args=[self.compromiso.pk],
        )

        self.client.force_authenticate(user=self.admin)

        respuesta = self.client.patch(
            self.url,
            {"tarea": "Tarea municipal vigente"},
            format="json",
        )

        self.assertEqual(respuesta.status_code, 200)

        self.client.force_authenticate(user=None)

    def test_CP_JOS_055_consultar_ediciones_con_jwt(self):
        """
        CP-JOS-055:
        El administrador consulta las modificaciones
        directas utilizando autenticación JWT.
        """

        respuesta = self.client.post(
            "/api/token/",
            {
                "username": self.admin.username,
                "password": CLAVE,
            },
            format="json",
        )

        self.assertEqual(respuesta.status_code, 200)

        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f"Bearer {respuesta.data['access']}"
            )
        )

        respuesta = self.client.get(
            self.url_auditoria
        )

        self.assertEqual(respuesta.status_code, 200)

        cambios = respuesta.data["cambios_directos"]

        self.assertEqual(len(cambios), 1)

        self.assertEqual(
            cambios[0]["antes"]["tarea"],
            "Tarea histórica reservada",
        )

        self.assertEqual(
            cambios[0]["despues"]["tarea"],
            "Tarea municipal vigente",
        )

        self.assertEqual(
            cambios[0]["modificado_por"],
            self.admin.get_full_name()
            or self.admin.username,
        )

        self.assertIn(
            "correcciones",
            respuesta.data,
        )

    def test_CP_JOS_056_visualizacion_web(self):
        """
        CP-JOS-056:
        El administrador visualiza los cambios
        anteriores y actuales desde la web.
        """

        self.client.force_login(self.admin)

        respuesta = self.client.get(
            self.url_web
        )

        self.assertEqual(respuesta.status_code, 200)

        self.assertContains(
            respuesta,
            "Historial de modificaciones del compromiso",
        )

        self.assertContains(
            respuesta,
            "Tarea histórica reservada",
        )

        self.assertContains(
            respuesta,
            "Tarea municipal vigente",
        )

        self.assertEqual(
            len(respuesta.context["cambios_directos"]),
            1,
        )

    def test_CP_JOS_057_proteger_historial_reservado(self):
        """
        CP-JOS-057:
        Los supervisores y funcionarios no reciben
        información reservada de modificaciones.
        """

        for usuario in (
            self.supervisor,
            self.funcionario,
        ):

            with self.subTest(usuario=usuario.username):

                self.client.force_authenticate(
                    user=usuario
                )

                respuesta = self.client.get(
                    self.url_auditoria
                )

                self.assertEqual(
                    respuesta.status_code,
                    403,
                )

                self.assertNotIn(
                    "cambios_directos",
                    respuesta.data,
                )

                self.client.force_authenticate(
                    user=None
                )

                self.client.force_login(usuario)

                respuesta = self.client.get(
                    self.url_web
                )

                self.assertEqual(
                    respuesta.status_code,
                    200,
                )

                self.assertNotContains(
                    respuesta,
                    "Tarea histórica reservada",
                )

                self.assertFalse(
                    respuesta.context[
                        "cambios_directos"
                    ].exists()
                )

                self.client.logout()

    def test_CP_JOS_058_aislamiento_de_compromisos(self):
        """
        CP-JOS-058:
        La auditoría no mezcla las modificaciones
        de diferentes compromisos.
        """

        otro = Compromiso.objects.create(
            tarea="Otro compromiso",
            creado_por=self.admin,
        )

        self.client.force_authenticate(
            user=self.admin
        )

        respuesta = self.client.patch(
            f"/api/compromisos/{otro.pk}/",
            {"tarea": "Modificacion de otro compromiso"},
            format="json",
        )

        self.assertEqual(respuesta.status_code, 200)

        respuesta = self.client.get(
            self.url_auditoria
        )

        self.assertEqual(respuesta.status_code, 200)

        self.assertEqual(
            len(respuesta.data["cambios_directos"]),
            1,
        )

        self.assertNotContains(
            respuesta,
            "Modificacion de otro compromiso",
        )

    def test_CP_JOS_059_compromiso_sin_modificaciones(self):
        """
        CP-JOS-059:
        Un compromiso sin modificaciones devuelve
        una lista vacía, sin errores.
        """

        nuevo = Compromiso.objects.create(
            tarea="Compromiso sin modificaciones",
            creado_por=self.admin,
        )

        self.client.force_authenticate(
            user=self.admin
        )

        respuesta = self.client.get(
            reverse(
                "api_compromiso_auditoria",
                args=[nuevo.pk],
            )
        )

        self.assertEqual(respuesta.status_code, 200)

        self.assertEqual(
            respuesta.data["cambios_directos"],
            [],
        )

    def test_CP_JOS_060_edicion_django_admin(self):
        """
        CP-JOS-060:
        Una modificación mediante Django Admin
        también genera un registro de auditoría.
        """

        compromiso = Compromiso.objects.get(
            pk=self.compromiso.pk
        )

        compromiso.tarea = "Tarea editada desde Django Admin"

        request = RequestFactory().post("/admin/")

        request.user = self.admin

        administrador = CompromisoAdmin(
            Compromiso,
            AdminSite(),
        )

        administrador.save_model(
            request,
            compromiso,
            form=None,
            change=True,
        )

        cambio = CambioCompromiso.objects.filter(
            compromiso=compromiso,
        ).latest("fecha", "pk")

        self.assertEqual(
            cambio.usuario_id,
            self.admin.pk,
        )

        self.assertEqual(
            cambio.antes["tarea"],
            "Tarea municipal vigente",
        )

        self.assertEqual(
            cambio.despues["tarea"],
            "Tarea editada desde Django Admin",
        )