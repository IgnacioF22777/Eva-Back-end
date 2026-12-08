"""
Pruebas de regresión EVA 4.

Autor: José Ignacio Villalobos.

Validación de la trazabilidad, visibilidad y verificación
de actividades entre funcionarios y supervisores.
"""

from django.core.exceptions import ValidationError
from django.urls import reverse

from .models import RegistroActividad
from .test_verificacion_tubo import BaseSeguimiento


class PruebasRevisionJose(BaseSeguimiento):

    def test_CP_JOS_001_autor_no_verifica_desde_modelo(self):
        """
        CP-JOS-001:
        El usuario que cargó una actividad a nombre de otro
        funcionario no puede aprobarla, rechazarla ni solicitar
        antecedentes.
        """

        registro = self.registro(
            self.ana,
            registrado_por=self.delegada,
        )

        estados = (
            RegistroActividad.APROBADA,
            RegistroActividad.RECHAZADA,
            RegistroActividad.ANTECEDENTES,
        )

        for estado in estados:

            with self.subTest(estado=estado):

                with self.assertRaisesMessage(
                    ValidationError,
                    "Quien cargó el registro no puede verificarlo.",
                ):

                    registro.verificar(
                        self.delegada,
                        estado,
                        "Revisión de prueba",
                    )

                registro.refresh_from_db()

                self.assertEqual(
                    registro.estado_verificacion,
                    RegistroActividad.PENDIENTE,
                )

                self.assertIsNone(
                    registro.verificado_por_id
                )

        # Un administrador distinto del autor puede verificar.
        registro.verificar(
            self.admin,
            RegistroActividad.APROBADA,
        )

        registro.refresh_from_db()

        self.assertEqual(
            registro.estado_verificacion,
            RegistroActividad.APROBADA,
        )

        self.assertEqual(
            registro.verificado_por_id,
            self.admin.pk,
        )

    def test_CP_JOS_002_funcionario_registra_supervisor_verifica(self):
        """
        CP-JOS-002:
        Un funcionario registra una actividad.

        El supervisor de su delegación puede visualizarla
        y aprobarla. Un supervisor de otra delegación no
        puede visualizarla ni verificarla.
        """

        # 1. El funcionario registra una actividad.

        self.client.force_login(self.ana)

        respuesta = self.client.post(
            reverse("actividades:crear"),
            {
                "actividad": self.visita.pk,
                "fecha_actividad": "2026-11-09",
                "solicitante_tipo": "VECINO",
                "nombre_usuario": "Vecino de prueba",
                "telefono_usuario": "912345678",
                "detalle": "Visita de prueba",
                "estado_tubo": "EN_PROCESO",
            },
        )

        self.assertEqual(
            respuesta.status_code,
            302,
        )

        registro = RegistroActividad.objects.get()

        self.assertEqual(
            registro.funcionario_id,
            self.ana.perfil.pk,
        )

        self.assertEqual(
            registro.registrado_por_id,
            self.ana.pk,
        )

        self.assertFalse(
            registro.cuenta_para_meta
        )

        # 2. Un supervisor de otra delegación no puede acceder.

        self.client.force_login(
            self.delegado_antena
        )

        lista = self.client.get(
            reverse("actividades:verificacion"),
            {
                "q": registro.codigo,
            },
        )

        self.assertEqual(
            lista.status_code,
            200,
        )

        self.assertNotIn(
            registro,
            list(lista.context["registros"]),
        )

        denegada = self.client.post(
            reverse(
                "actividades:verificar",
                args=[registro.pk],
            ),
            {
                "estado": "APROBADA",
            },
        )

        self.assertEqual(
            denegada.status_code,
            404,
        )

        # 3. El supervisor de la misma delegación puede acceder.

        self.client.force_login(
            self.delegada
        )

        lista = self.client.get(
            reverse("actividades:verificacion"),
            {
                "q": registro.codigo,
            },
        )

        self.assertContains(
            lista,
            registro.codigo,
        )

        self.assertIn(
            registro,
            list(lista.context["registros"]),
        )

        # 4. El supervisor aprueba la actividad.

        aprobada = self.client.post(
            reverse(
                "actividades:verificar",
                args=[registro.pk],
            ),
            {
                "estado": "APROBADA",
            },
        )

        self.assertEqual(
            aprobada.status_code,
            302,
        )

        registro.refresh_from_db()

        self.assertEqual(
            registro.estado_verificacion,
            RegistroActividad.APROBADA,
        )

        self.assertEqual(
            registro.verificado_por_id,
            self.delegada.pk,
        )

        self.assertTrue(
            registro.cuenta_para_meta
        )

        # 5. El funcionario consulta su actividad.

        self.client.force_login(
            self.ana
        )

        listado_funcionario = self.client.get(
            reverse("actividades:lista")
        )

        self.assertContains(
            listado_funcionario,
            registro.codigo,
        )