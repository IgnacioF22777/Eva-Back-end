"""
Pruebas de API de auditoría EVA 4.

Autor: José Ignacio Villalobos.
"""

from django.urls import reverse

from rest_framework.test import APITestCase

from delegacionesAPP.models import Delegacion, Servicio

from seguridadAPP.perfiles import (
    ADMINISTRADOR,
    ADMINISTRATIVO,
    SUPERVISOR,
)

from seguridadAPP.roles import sincronizar_roles

from .models import Compromiso, CorreccionHistorial

from .transacciones import (
    asignar_compromiso,
    corregir_asignacion,
    corregir_avance,
    registrar_avance,
)

from .tests import CLAVE, crear_usuario


class PruebasAPIAuditoriaJose(APITestCase):

    @classmethod
    def setUpTestData(cls):

        sincronizar_roles()

        cls.centro = Delegacion.objects.create(
            nombre="Delegacion Centro",
            direccion="Direccion Centro",
            encargado="Encargado Centro",
            email="centro.api.auditoria@example.com",
            telefono="51 2 000 000",
            celular="+56 9 1111 1111",
        )

        cls.servicio = Servicio.objects.create(
            nombre="Aseo",
            delegacion=cls.centro,
        )

        cls.admin = crear_usuario(
            "13.333.333-3",
            "admin.api.auditoria@example.com",
            ADMINISTRADOR,
        )

        cls.supervisor = crear_usuario(
            "14.444.444-4",
            "supervisor.api.auditoria@example.com",
            SUPERVISOR,
            delegacion=cls.centro,
        )

        cls.funcionario = crear_usuario(
            "15.555.555-5",
            "funcionario.api.auditoria@example.com",
            ADMINISTRATIVO,
            delegacion=cls.centro,
        )

        cls.compromiso = Compromiso.objects.create(
            tarea="Mejorar luminarias",
            creado_por=cls.admin,
        )

        cls.asignacion, _ = asignar_compromiso(
            cls.admin,
            cls.compromiso.pk,
            cls.centro.pk,
            cls.servicio.pk,
            "Observacion original",
        )

        corregir_asignacion(
            cls.admin,
            cls.asignacion.pk,
            "Observacion corregida",
        )

        cls.avance, _ = registrar_avance(
            cls.funcionario,
            cls.compromiso.pk,
            60,
            "Evidencia original",
            "Trabajo iniciado",
        )

        corregir_avance(
            cls.funcionario,
            cls.avance.pk,
            evidencia="Evidencia corregida",
        )

    def setUp(self):

        self.url = reverse(
            "api_compromiso_auditoria",
            args=[self.compromiso.pk],
        )

    def autenticar_jwt(self, usuario):

        self.client.force_authenticate(user=None)

        self.client.credentials()

        respuesta = self.client.post(
            "/api/token/",
            {
                "username": usuario.username,
                "password": CLAVE,
            },
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            200,
        )

        self.client.credentials(
            HTTP_AUTHORIZATION=(
                f"Bearer {respuesta.data['access']}"
            )
        )

    def test_CP_JOS_041_admin_consulta_con_jwt(self):
        """
        CP-JOS-041:
        El administrador consulta la auditoría
        completa mediante un JWT válido.
        """

        self.autenticar_jwt(self.admin)

        respuesta = self.client.get(self.url)

        self.assertEqual(
            respuesta.status_code,
            200,
        )

        self.assertEqual(
            respuesta.data["compromiso"],
            self.compromiso.pk,
        )

        self.assertEqual(
            respuesta.data["creado_por"],
            self.admin.get_full_name()
            or self.admin.username,
        )

        self.assertIsNotNone(
            respuesta.data["fecha_creacion"]
        )

        self.assertEqual(
            len(respuesta.data["correcciones"]),
            2,
        )

        correcciones = respuesta.data["correcciones"]

        correccion_asignacion = next(
            item for item in correcciones
            if item["asignacion"] == self.asignacion.pk
        )

        correccion_avance = next(
            item for item in correcciones
            if item["avance"] == self.avance.pk
        )

        self.assertEqual(
            correccion_asignacion["antes"],
            {"observacion": "Observacion original"},
        )

        self.assertEqual(
            correccion_asignacion["despues"],
            {"observacion": "Observacion corregida"},
        )

        self.assertEqual(
            correccion_avance["antes"]["evidencia"],
            "Evidencia original",
        )

        self.assertEqual(
            correccion_avance["despues"]["evidencia"],
            "Evidencia corregida",
        )

        self.assertEqual(
            correccion_avance["corregido_por"],
            self.funcionario.get_full_name()
            or self.funcionario.username,
        )

        self.assertIn(
            "no-store",
            respuesta["Cache-Control"],
        )

    def test_CP_JOS_042_restringir_perfiles(self):
        """
        CP-JOS-042:
        Supervisores y funcionarios no consultan
        la información reservada de auditoría.
        """

        for usuario in (
            self.supervisor,
            self.funcionario,
        ):

            with self.subTest(usuario=usuario.username):

                self.autenticar_jwt(usuario)

                respuesta = self.client.get(
                    self.url
                )

                self.assertEqual(
                    respuesta.status_code,
                    403,
                )

                self.assertNotIn(
                    "correcciones",
                    respuesta.data,
                )

    def test_CP_JOS_043_sin_autenticacion(self):
        """
        CP-JOS-043:
        El endpoint rechaza solicitudes
        sin autenticación.
        """

        respuesta = self.client.get(self.url)

        self.assertEqual(
            respuesta.status_code,
            401,
        )

    def test_CP_JOS_044_datos_historicos_desconocidos(self):
        """
        CP-JOS-044:
        Los datos históricos desconocidos
        se devuelven como null.
        """

        Compromiso.objects.filter(
            pk=self.compromiso.pk
        ).update(
            creado_por=None,
            fecha_creacion=None,
        )

        self.autenticar_jwt(self.admin)

        respuesta = self.client.get(self.url)

        self.assertEqual(
            respuesta.status_code,
            200,
        )

        self.assertIsNone(
            respuesta.data["creado_por"]
        )

        self.assertIsNone(
            respuesta.data["fecha_creacion"]
        )

    def test_CP_JOS_045_compromiso_inexistente(self):
        """
        CP-JOS-045:
        Un compromiso inexistente devuelve 404.
        """

        self.autenticar_jwt(self.admin)

        url = reverse(
            "api_compromiso_auditoria",
            args=[999999],
        )

        respuesta = self.client.get(url)

        self.assertEqual(
            respuesta.status_code,
            404,
        )

    def test_CP_JOS_046_aislamiento_de_historial(self):
        """
        CP-JOS-046:
        La auditoría devuelve exclusivamente
        las correcciones del compromiso solicitado.
        """

        otro = Compromiso.objects.create(
            tarea="Otro compromiso",
            creado_por=self.admin,
        )

        asignacion, _ = asignar_compromiso(
            self.admin,
            otro.pk,
            self.centro.pk,
            self.servicio.pk,
            "Observacion de otro compromiso",
        )

        corregir_asignacion(
            self.admin,
            asignacion.pk,
            "Correccion de otro compromiso",
        )

        self.autenticar_jwt(self.admin)

        respuesta = self.client.get(self.url)

        self.assertEqual(
            respuesta.status_code,
            200,
        )

        self.assertEqual(
            len(respuesta.data["correcciones"]),
            2,
        )

        self.assertNotContains(
            respuesta,
            "Correccion de otro compromiso",
        )

    def test_CP_JOS_047_auditoria_solo_lectura(self):
        """
        CP-JOS-047:
        La API de auditoría no permite crear,
        modificar ni eliminar registros.
        """

        self.autenticar_jwt(self.admin)

        cantidad_original = (
            CorreccionHistorial.objects.count()
        )

        for metodo in (
            "post",
            "put",
            "patch",
            "delete",
        ):

            with self.subTest(metodo=metodo):

                respuesta = getattr(
                    self.client,
                    metodo,
                )(
                    self.url,
                    {
                        "antes": {},
                        "despues": {},
                    },
                    format="json",
                )

                self.assertEqual(
                    respuesta.status_code,
                    405,
                )

        self.assertEqual(
            CorreccionHistorial.objects.count(),
            cantidad_original,
        )