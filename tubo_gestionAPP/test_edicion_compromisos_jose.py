"""
Pruebas de auditoría de edición directa EVA 4.

Autor: José Ignacio Villalobos.
"""

from unittest.mock import patch

from django.test import override_settings
from django.urls import reverse
from rest_framework.test import APITestCase

from seguridadAPP.perfiles import ADMINISTRADOR
from seguridadAPP.roles import sincronizar_roles

from .models import CambioCompromiso, Compromiso
from .tests import crear_usuario


class PruebasEdicionCompromisosJose(APITestCase):

    @classmethod
    def setUpTestData(cls):

        sincronizar_roles()

        cls.admin = crear_usuario(
            "13.333.333-3",
            "admin.edicion@example.com",
            ADMINISTRADOR,
        )

        cls.compromiso = Compromiso.objects.create(
            tarea="Tarea original",
            creado_por=cls.admin,
        )

    def setUp(self):

        self.url = (
            f"/api/compromisos/{self.compromiso.pk}/"
        )

    def test_CP_JOS_048_edicion_api_auditada(self):
        """
        CP-JOS-048:
        Una edición mediante API conserva la tarea anterior.
        """

        self.client.force_authenticate(user=self.admin)

        respuesta = self.client.patch(
            self.url,
            {"tarea": "Tarea actualizada"},
            format="json",
        )

        self.assertEqual(respuesta.status_code, 200)

        cambio = CambioCompromiso.objects.get(
            compromiso=self.compromiso
        )

        self.assertEqual(cambio.usuario_id, self.admin.pk)

        self.assertEqual(
            cambio.antes,
            {"tarea": "Tarea original", "activo": True},
        )

        self.assertEqual(
            cambio.despues,
            {"tarea": "Tarea actualizada", "activo": True},
        )

    def test_CP_JOS_049_edicion_web_auditada(self):
        """
        CP-JOS-049:
        Una edición web registra los valores anteriores y nuevos.
        """

        self.client.force_login(self.admin)

        respuesta = self.client.post(
            reverse(
                "compromiso_editar",
                args=[self.compromiso.pk],
            ),
            {"tarea": "Tarea editada desde web"},
        )

        self.assertEqual(respuesta.status_code, 302)

        cambio = CambioCompromiso.objects.get(
            compromiso=self.compromiso
        )

        self.assertEqual(
            cambio.antes["tarea"],
            "Tarea original",
        )

        self.assertEqual(
            cambio.despues["tarea"],
            "Tarea editada desde web",
        )

        self.assertEqual(cambio.usuario_id, self.admin.pk)

    def test_CP_JOS_050_baja_y_reactivacion_api(self):
        """
        CP-JOS-050:
        La baja lógica y la reactivación quedan registradas.
        """

        self.client.force_authenticate(user=self.admin)

        respuesta = self.client.post(
            self.url + "desactivar/",
            format="json",
        )

        self.assertEqual(respuesta.status_code, 200)

        respuesta = self.client.post(
            self.url + "reactivar/",
            format="json",
        )

        self.assertEqual(respuesta.status_code, 200)

        cambios = list(
            CambioCompromiso.objects.filter(
                compromiso=self.compromiso
            ).order_by("fecha", "pk")
        )

        self.assertEqual(len(cambios), 2)

        self.assertTrue(cambios[0].antes["activo"])
        self.assertFalse(cambios[0].despues["activo"])

        self.assertFalse(cambios[1].antes["activo"])
        self.assertTrue(cambios[1].despues["activo"])

    def test_CP_JOS_051_cambio_estado_web(self):
        """
        CP-JOS-051:
        La baja lógica desde la web genera auditoría.
        """

        self.client.force_login(self.admin)

        respuesta = self.client.post(
            reverse(
                "compromiso_cambiar_estado",
                args=[self.compromiso.pk],
            )
        )

        self.assertEqual(respuesta.status_code, 302)

        cambio = CambioCompromiso.objects.get(
            compromiso=self.compromiso
        )

        self.assertTrue(cambio.antes["activo"])
        self.assertFalse(cambio.despues["activo"])

    def test_CP_JOS_052_sin_cambios_reales(self):
        """
        CP-JOS-052:
        Una edición idéntica o inválida no genera auditoría.
        """

        self.client.force_authenticate(user=self.admin)

        respuesta = self.client.patch(
            self.url,
            {"tarea": "Tarea original"},
            format="json",
        )

        self.assertEqual(respuesta.status_code, 200)

        respuesta = self.client.patch(
            self.url,
            {"tarea": ""},
            format="json",
        )

        self.assertEqual(respuesta.status_code, 400)

        self.assertFalse(
            CambioCompromiso.objects.exists()
        )

    @override_settings(DEBUG=False)
    def test_CP_JOS_053_atomicidad_edicion(self):
        """
        CP-JOS-053:
        Un fallo de auditoria devuelve HTTP 500
        y revierte completamente la edicion.
        """

        self.client.force_authenticate(user=self.admin)

        with patch(
            "tubo_gestionAPP.auditoria."
            "CambioCompromiso.objects.create",
            side_effect=RuntimeError("Fallo de auditoria"),
        ) as crear_auditoria:

            respuesta = self.client.patch(
                self.url,
                {"tarea": "Tarea que debe revertirse"},
                format="json",
            )

            crear_auditoria.assert_called_once()

        self.assertEqual(
            respuesta.status_code,
            500,
        )

        self.assertIn(
            "detail",
            respuesta.data,
        )

        self.assertNotIn(
            "Fallo de auditoria",
            respuesta.data["detail"],
        )

        self.compromiso.refresh_from_db()

        self.assertEqual(
            self.compromiso.tarea,
            "Tarea original",
        )

        self.assertTrue(
            self.compromiso.activo
        )

        self.assertFalse(
            CambioCompromiso.objects.exists()
        )

    def test_CP_JOS_054_conservar_auditoria_al_eliminar(self):
        """
        CP-JOS-054:
        Una eliminación definitiva permitida conserva
        la auditoría de ediciones anteriores.
        """

        self.client.force_authenticate(user=self.admin)

        identificador = self.compromiso.pk

        respuesta = self.client.patch(
            self.url,
            {"tarea": "Tarea antes de eliminar"},
            format="json",
        )

        self.assertEqual(respuesta.status_code, 200)

        respuesta = self.client.delete(self.url)

        self.assertEqual(respuesta.status_code, 204)

        self.assertFalse(
            Compromiso.objects.filter(
                pk=identificador
            ).exists()
        )

        cambio = CambioCompromiso.objects.get(
            compromiso_pk=identificador
        )

        self.assertIsNone(cambio.compromiso_id)

        self.assertEqual(
            cambio.despues["tarea"],
            "Tarea antes de eliminar",
        )
