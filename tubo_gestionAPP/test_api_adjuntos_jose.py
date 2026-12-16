"""
Pruebas de integración EVA 4.

Autor: José Ignacio Villalobos.

Descarga protegida de evidencias mediante JWT,
control de permisos y restricciones territoriales.
"""

import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from django.urls import reverse

from rest_framework.test import APITestCase

from delegacionesAPP.models import Delegacion, Servicio

from seguridadAPP.perfiles import (
    ADMINISTRADOR,
    ADMINISTRATIVO,
    SUPERVISOR,
)

from seguridadAPP.roles import sincronizar_roles

from .models import (
    AdjuntoAvance,
    AsignacionCompromiso,
    Compromiso,
)

from .tests import CLAVE, crear_usuario


class PruebasAPIEvidenciasJose(APITestCase):

    CONTENIDO = b"%PDF-1.4 evidencia de prueba SGR"

    @classmethod
    def setUpTestData(cls):

        sincronizar_roles()

        cls.centro = Delegacion.objects.create(
            nombre="Delegacion Centro",
            direccion="Direccion Centro",
            encargado="Encargado Centro",
            email="centro.adjuntos@example.com",
            telefono="51 2 000 000",
            celular="+56 9 1111 1111",
        )

        cls.rural = Delegacion.objects.create(
            nombre="Delegacion Rural",
            direccion="Direccion Rural",
            encargado="Encargado Rural",
            email="rural.adjuntos@example.com",
            telefono="51 2 000 001",
            celular="+56 9 2222 2222",
        )

        cls.servicio = Servicio.objects.create(
            delegacion=cls.centro,
            nombre="Aseo",
        )

        cls.admin = crear_usuario(
            "13.333.333-3",
            "admin.adjuntos@example.com",
            ADMINISTRADOR,
        )

        cls.supervisor = crear_usuario(
            "14.444.444-4",
            "supervisor.adjuntos@example.com",
            SUPERVISOR,
            delegacion=cls.centro,
        )

        cls.administrativo = crear_usuario(
            "15.555.555-5",
            "funcionario.adjuntos@example.com",
            ADMINISTRATIVO,
            delegacion=cls.centro,
        )

        cls.administrativo_rural = crear_usuario(
            "16.666.666-6",
            "rural.funcionario@example.com",
            ADMINISTRATIVO,
            delegacion=cls.rural,
        )

        cls.supervisor_rural = crear_usuario(
            "17.777.777-7",
            "rural.supervisor@example.com",
            SUPERVISOR,
            delegacion=cls.rural,
        )

        cls.sin_permisos = get_user_model().objects.create_user(
            username="usuario_sin_permisos",
            password=CLAVE,
        )

        cls.compromiso = Compromiso.objects.create(
            tarea="Mejorar luminarias",
            cumplimiento=0,
            delegacion=cls.centro,
            servicio=cls.servicio,
        )

        AsignacionCompromiso.objects.create(
            compromiso=cls.compromiso,
            delegacion=cls.centro,
            servicio=cls.servicio,
            usuario_asignador=cls.admin,
        )

    def setUp(self):

        directorio = tempfile.TemporaryDirectory()

        self.addCleanup(directorio.cleanup)

        configuracion = override_settings(
            MEDIA_ROOT=directorio.name
        )

        configuracion.enable()

        self.addCleanup(configuracion.disable)

        self.client.force_authenticate(
            user=self.administrativo
        )

        respuesta = self.client.post(
            "/api/avances/",
            {
                "compromiso": self.compromiso.pk,
                "porcentaje_avance": 60,
                "evidencia": "Acta de respaldo",
                "observacion": "Prueba EVA 4",
                "adjuntos": [
                    SimpleUploadedFile(
                        "acta.pdf",
                        self.CONTENIDO,
                        content_type="application/pdf",
                    )
                ],
            },
            format="multipart",
        )

        self.assertEqual(respuesta.status_code, 201)

        self.datos_avance = respuesta.data

        self.adjunto = AdjuntoAvance.objects.get(
            pk=respuesta.data["adjuntos"][0]["id"]
        )

        self.url = reverse(
            "api_adjunto_descargar",
            args=[self.adjunto.pk],
        )

        self.client.force_authenticate(user=None)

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

        self.assertEqual(respuesta.status_code, 200)

        token = respuesta.data["access"]

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {token}"
        )

    def comprobar_archivo(self, respuesta):

        try:
            self.assertEqual(
                respuesta.status_code,
                200,
            )

            self.assertTrue(respuesta.streaming)

            self.assertEqual(
                b"".join(respuesta.streaming_content),
                self.CONTENIDO,
            )

            self.assertIn(
                "attachment",
                respuesta["Content-Disposition"],
            )

            self.assertIn(
                "acta.pdf",
                respuesta["Content-Disposition"],
            )

            self.assertEqual(
                respuesta["X-Content-Type-Options"],
                "nosniff",
            )

            self.assertIn(
                "no-store",
                respuesta["Cache-Control"],
            )

        finally:
            # Consumir el stream pendiente permite que Django
            # cierre la respuesta sin invalidar la conexion de prueba.
            if respuesta.streaming and not respuesta.closed:
                for _ in respuesta.streaming_content:
                    pass

    def test_CP_JOS_004_descarga_con_jwt(self):
        """
        CP-JOS-004:
        El funcionario descarga la evidencia mediante JWT.
        """

        self.autenticar_jwt(self.administrativo)

        respuesta = self.client.get(self.url)

        self.comprobar_archivo(respuesta)

    def test_CP_JOS_005_sin_autenticacion(self):
        """
        CP-JOS-005:
        Una solicitud sin autenticación recibe 401.
        """

        respuesta = self.client.get(self.url)

        self.assertEqual(respuesta.status_code, 401)

    def test_CP_JOS_006_funcionario_de_otra_delegacion(self):
        """
        CP-JOS-006:
        Un funcionario de otra delegación recibe 403.
        """

        self.autenticar_jwt(self.administrativo_rural)

        respuesta = self.client.get(self.url)

        self.assertEqual(respuesta.status_code, 403)

    def test_CP_JOS_007_supervisor_de_otra_delegacion(self):
        """
        CP-JOS-007:
        Un supervisor no descarga evidencias de otra delegación.
        """

        self.autenticar_jwt(self.supervisor_rural)

        respuesta = self.client.get(self.url)

        self.assertEqual(respuesta.status_code, 403)

    def test_CP_JOS_008_supervisor_misma_delegacion(self):
        """
        CP-JOS-008:
        El supervisor descarga evidencias de su delegación.
        """

        self.autenticar_jwt(self.supervisor)

        respuesta = self.client.get(self.url)

        self.comprobar_archivo(respuesta)

    def test_CP_JOS_009_administrador_descarga(self):
        """
        CP-JOS-009:
        El administrador puede descargar evidencias.
        """

        self.autenticar_jwt(self.admin)

        respuesta = self.client.get(self.url)

        self.comprobar_archivo(respuesta)

    def test_CP_JOS_010_adjunto_inexistente(self):
        """
        CP-JOS-010:
        Un identificador inexistente devuelve 404.
        """

        self.autenticar_jwt(self.admin)

        respuesta = self.client.get(
            reverse(
                "api_adjunto_descargar",
                args=[999999],
            )
        )

        self.assertEqual(respuesta.status_code, 404)

    def test_CP_JOS_011_archivo_fisico_inexistente(self):
        """
        CP-JOS-011:
        Si el archivo físico no existe, se devuelve 404.
        """

        self.adjunto.archivo.storage.delete(
            self.adjunto.archivo.name
        )

        self.autenticar_jwt(self.administrativo)

        respuesta = self.client.get(self.url)

        self.assertEqual(respuesta.status_code, 404)

    def test_CP_JOS_012_serializador_conserva_ambas_rutas(self):
        """
        CP-JOS-012:
        La API conserva la descarga web y agrega la descarga JWT.
        """

        datos = self.datos_avance["adjuntos"][0]

        self.assertEqual(
            datos["descarga"],
            reverse(
                "adjunto_descargar",
                args=[self.adjunto.pk],
            ),
        )

        self.assertEqual(
            datos["descarga_api"],
            self.url,
        )

    def test_CP_JOS_013_usuario_sin_permisos(self):
        """
        CP-JOS-013:
        Un usuario autenticado sin permiso de consulta
        no puede descargar evidencias.
        """

        self.client.force_authenticate(
            user=self.sin_permisos
        )

        respuesta = self.client.get(self.url)

        self.assertEqual(respuesta.status_code, 403)

    def test_CP_JOS_014_descarga_web_sigue_funcionando(self):
        """
        CP-JOS-014:
        Se conserva la descarga mediante sesión web.
        """

        self.client.force_login(self.administrativo)

        respuesta = self.client.get(
            reverse(
                "adjunto_descargar",
                args=[self.adjunto.pk],
            )
        )

        try:
            self.assertEqual(respuesta.status_code, 200)

            self.assertEqual(
                b"".join(respuesta.streaming_content),
                self.CONTENIDO,
            )

        finally:
            # Consumir el stream pendiente permite que Django
            # cierre la respuesta sin invalidar la conexion de prueba.
            if respuesta.streaming and not respuesta.closed:
                for _ in respuesta.streaming_content:
                    pass

    def test_CP_JOS_015_swagger_documenta_descarga(self):
        """
        CP-JOS-015:
        El endpoint de descarga aparece en OpenAPI.
        """

        self.autenticar_jwt(self.admin)

        respuesta = self.client.get("/api/schema/")

        self.assertEqual(respuesta.status_code, 200)

        self.assertIn(
            "/api/adjuntos/",
            respuesta.content.decode("utf-8"),
        )