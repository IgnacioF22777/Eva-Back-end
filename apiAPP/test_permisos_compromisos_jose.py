"""
Pruebas de permisos de compromisos EVA 4.

Autor: José Ignacio Villalobos.

Comprueba la consistencia de las restricciones
entre la aplicación web y la API REST.
"""

from django.urls import reverse

from delegacionesAPP.models import Servicio
from tubo_gestionAPP.models import Compromiso
from tubo_gestionAPP.tests import CLAVE

from .tests import BaseAPI


class PruebasPermisosCompromisosJose(BaseAPI):

    @classmethod
    def setUpTestData(cls):

        super().setUpTestData()

        cls.servicio = Servicio.objects.create(
            nombre="Aseo",
            delegacion=cls.centro,
        )

        cls.libre = Compromiso.objects.create(
            tarea="Compromiso sin asignar",
            creado_por=cls.admin,
        )

        cls.asignado = Compromiso.objects.create(
            tarea="Compromiso de Centro",
            delegacion=cls.centro,
            creado_por=cls.admin,
        )

        cls.inactivo = Compromiso.objects.create(
            tarea="Compromiso inactivo",
            activo=False,
            creado_por=cls.admin,
        )

    def setUp(self):

        self.url_libre = (
            f"/api/compromisos/{self.libre.pk}/"
        )

        self.url_asignado = (
            f"/api/compromisos/{self.asignado.pk}/"
        )

        self.url_inactivo = (
            f"/api/compromisos/{self.inactivo.pk}/"
        )

    def test_CP_JOS_034_supervisor_consulta_sin_asignar(self):
        """
        CP-JOS-034:
        El supervisor conserva acceso de lectura
        a los compromisos sin asignar.
        """

        self.como(self.supervisor)

        respuesta = self.client.get(
            self.url_libre
        )

        self.assertEqual(
            respuesta.status_code,
            200,
        )

        self.assertEqual(
            respuesta.data["id"],
            self.libre.pk,
        )

    def test_CP_JOS_035_supervisor_no_edita_sin_asignar(self):
        """
        CP-JOS-035:
        La API bloquea PUT y PATCH sobre compromisos
        sin asignar, incluso con un JWT válido.
        """

        respuesta = self.client.post(
            "/api/token/",
            {
                "username": self.supervisor.username,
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

        for metodo in ("put", "patch"):

            with self.subTest(metodo=metodo):

                respuesta = getattr(
                    self.client,
                    metodo,
                )(
                    self.url_libre,
                    {"tarea": "Modificacion no autorizada"},
                    format="json",
                )

                self.assertEqual(
                    respuesta.status_code,
                    403,
                )

        self.libre.refresh_from_db()

        self.assertEqual(
            self.libre.tarea,
            "Compromiso sin asignar",
        )

    def test_CP_JOS_036_supervisor_no_elimina_sin_asignar(self):
        """
        CP-JOS-036:
        El supervisor no elimina definitivamente
        un compromiso sin asignar.
        """

        self.como(self.supervisor)

        respuesta = self.client.delete(
            self.url_libre
        )

        self.assertEqual(
            respuesta.status_code,
            403,
        )

        self.assertTrue(
            Compromiso.objects.filter(
                pk=self.libre.pk
            ).exists()
        )

    def test_CP_JOS_037_supervisor_no_cambia_estado(self):
        """
        CP-JOS-037:
        El supervisor no desactiva ni reactiva
        compromisos sin delegación.
        """

        self.como(self.supervisor)

        respuesta = self.client.post(
            self.url_libre + "desactivar/",
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            403,
        )

        respuesta = self.client.post(
            self.url_inactivo + "reactivar/",
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            403,
        )

        self.libre.refresh_from_db()
        self.inactivo.refresh_from_db()

        self.assertTrue(self.libre.activo)
        self.assertFalse(self.inactivo.activo)

    def test_CP_JOS_038_supervisor_edita_su_delegacion(self):
        """
        CP-JOS-038:
        El supervisor conserva la edición de los
        compromisos de su propia delegación.
        """

        self.como(self.supervisor)

        respuesta = self.client.patch(
            self.url_asignado,
            {
                "tarea": "Compromiso de Centro actualizado",
            },
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            200,
        )

        self.asignado.refresh_from_db()

        self.assertEqual(
            self.asignado.tarea,
            "Compromiso de Centro actualizado",
        )

    def test_CP_JOS_039_administrador_conserva_permisos(self):
        """
        CP-JOS-039:
        El administrador conserva la edición,
        desactivación y reactivación de compromisos
        sin delegación.
        """

        self.como(self.admin)

        respuesta = self.client.patch(
            self.url_libre,
            {
                "tarea": "Compromiso administrado",
            },
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            200,
        )

        respuesta = self.client.post(
            self.url_libre + "desactivar/",
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            200,
        )

        self.libre.refresh_from_db()

        self.assertFalse(self.libre.activo)

        respuesta = self.client.post(
            self.url_libre + "reactivar/",
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            200,
        )

        self.libre.refresh_from_db()

        self.assertTrue(self.libre.activo)

        self.assertEqual(
            self.libre.tarea,
            "Compromiso administrado",
        )

    def test_CP_JOS_040_supervisor_conserva_asignacion(self):
        """
        CP-JOS-040:
        La protección de edición no impide que
        el supervisor asigne un compromiso libre
        a su propia delegación mediante T1.
        """

        self.como(self.supervisor)

        respuesta = self.client.post(
            "/api/asignaciones/",
            {
                "compromiso": self.libre.pk,
                "delegacion": self.centro.pk,
                "servicio": self.servicio.pk,
                "observacion": "Asignacion autorizada",
            },
            format="json",
        )

        self.assertEqual(
            respuesta.status_code,
            201,
        )

        self.libre.refresh_from_db()

        self.assertEqual(
            self.libre.delegacion_id,
            self.centro.pk,
        )

        self.assertEqual(
            self.libre.servicio_id,
            self.servicio.pk,
        )

        self.client.force_authenticate(user=None)
        self.client.force_login(self.supervisor)

        respuesta = self.client.get(
            reverse(
                "compromiso_historial",
                args=[self.libre.pk],
            )
        )

        self.assertEqual(
            respuesta.status_code,
            200,
        )