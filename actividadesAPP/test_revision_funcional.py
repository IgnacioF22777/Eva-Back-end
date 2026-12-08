"""Revisión funcional tras la evaluación del 4-12 (Proyecto Integrado).

CP-REV-012  El Supervisor registra una actividad a nombre de un funcionario
            de su delegación: le aparece al funcionario en «Mis actividades»
            y queda registrado quién la cargó.
CP-REV-013  El Supervisor no puede registrar a nombre de un funcionario de
            otra delegación (el servidor rechaza el id enviado a mano).
CP-REV-014  El Administrativo no puede registrar a nombre de otro: un campo
            «para_funcionario» agregado al POST se ignora.
CP-REV-015  El Administrador (sin ficha de funcionario) registra a nombre de
            cualquier funcionario; antes respondía 403.
CP-REV-016  Quien cargó un registro a nombre de otro no puede verificarlo.
CP-REV-017  Si el Supervisor no elige a nadie, registra a su propio nombre
            como antes.
CP-REV-018  El panel del Administrativo avisa los hitos a su cargo y las
            actividades cargadas a su nombre.
"""

from datetime import date

from django.urls import reverse

from comunidadAPP.models import Hito

from .models import RegistroActividad
from .test_verificacion_tubo import BaseSeguimiento


class PruebasRegistroANombreDe(BaseSeguimiento):

    def datos(self, **cambios):
        datos = {
            "actividad": self.visita.pk,
            "fecha_actividad": "2026-11-09",
            "solicitante_tipo": "VECINO",
            "nombre_usuario": "María González",
            "telefono_usuario": "912345678",
            "detalle": "Visita a terreno encargada por la delegada",
            "estado_tubo": "EN_PROCESO",
        }
        datos.update(cambios)
        return datos

    def test_CP_REV_012_supervisor_registra_para_funcionario_de_su_delegacion(self):
        """CP-REV-012: la actividad le llega al funcionario de la delegación."""
        self.client.force_login(self.delegada)
        formulario = self.client.get(reverse("actividades:crear"))
        self.assertContains(formulario, "Registrar a nombre de")
        self.assertContains(formulario, "Ana Prueba (Centro)")
        self.assertNotContains(formulario, "Luis Prueba (Antena)")

        respuesta = self.client.post(
            reverse("actividades:crear"), self.datos(para_funcionario=self.ana.perfil.pk)
        )
        registro = RegistroActividad.objects.get()
        self.assertRedirects(
            respuesta,
            f"{reverse('actividades:verificacion')}?estado=TODOS&q={registro.codigo}",
            fetch_redirect_response=False,
        )
        self.assertEqual(registro.funcionario, self.ana.perfil)
        self.assertEqual(registro.registrado_por, self.delegada)
        self.assertEqual(registro.estado_verificacion, RegistroActividad.PENDIENTE)

        self.client.force_login(self.ana)
        lista = self.client.get(reverse("actividades:lista"))
        self.assertContains(lista, registro.codigo)
        self.assertContains(lista, "Cargada por Delegada Prueba")

    def test_CP_REV_013_supervisor_no_registra_para_otra_delegacion(self):
        """CP-REV-013: un funcionario de otra delegación es una opción inválida."""
        self.client.force_login(self.delegada)
        respuesta = self.client.post(
            reverse("actividades:crear"), self.datos(para_funcionario=self.luis.perfil.pk)
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(RegistroActividad.objects.exists())
        self.assertIn("para_funcionario", respuesta.context["form"].errors)

    def test_CP_REV_014_administrativo_no_registra_para_otro(self):
        """CP-REV-014: el Administrativo siempre registra a su nombre."""
        self.client.force_login(self.ana)
        self.assertNotContains(self.client.get(reverse("actividades:crear")), "Registrar a nombre de")
        self.client.post(
            reverse("actividades:crear"), self.datos(para_funcionario=self.beto.perfil.pk)
        )
        registro = RegistroActividad.objects.get()
        self.assertEqual(registro.funcionario, self.ana.perfil)
        self.assertEqual(registro.registrado_por, self.ana)

    def test_CP_REV_015_administrador_sin_ficha_registra_para_funcionario(self):
        """CP-REV-015: el Administrador ya no recibe 403 al registrar."""
        self.client.force_login(self.admin)
        formulario = self.client.get(reverse("actividades:crear"))
        self.assertEqual(formulario.status_code, 200)
        self.assertContains(formulario, "Seleccione el funcionario")

        # Sin elegir funcionario no se puede guardar.
        sin_elegir = self.client.post(reverse("actividades:crear"), self.datos())
        self.assertEqual(sin_elegir.status_code, 200)
        self.assertFalse(RegistroActividad.objects.exists())

        self.client.post(reverse("actividades:crear"), self.datos(para_funcionario=self.luis.perfil.pk))
        registro = RegistroActividad.objects.get()
        self.assertEqual(registro.funcionario, self.luis.perfil)
        self.assertEqual(registro.registrado_por, self.admin)

    def test_CP_REV_016_quien_cargo_el_registro_no_lo_verifica(self):
        """CP-REV-016: nadie aprueba lo que él mismo ingresó."""
        registro = self.registro(self.ana, registrado_por=self.delegada)
        self.client.force_login(self.delegada)
        lista = self.client.get(reverse("actividades:verificacion"))
        self.assertContains(lista, "Usted cargó este registro")
        respuesta = self.client.post(
            reverse("actividades:verificar", args=[registro.pk]), {"estado": "APROBADA"}
        )
        self.assertEqual(respuesta.status_code, 403)
        registro.refresh_from_db()
        self.assertEqual(registro.estado_verificacion, RegistroActividad.PENDIENTE)

        # El Administrador sí puede verificarlo.
        self.client.force_login(self.admin)
        self.client.post(reverse("actividades:verificar", args=[registro.pk]), {"estado": "APROBADA"})
        registro.refresh_from_db()
        self.assertEqual(registro.estado_verificacion, RegistroActividad.APROBADA)

    def test_CP_REV_017_supervisor_sin_elegir_registra_a_su_nombre(self):
        """CP-REV-017: se conserva el comportamiento anterior."""
        self.client.force_login(self.delegada)
        respuesta = self.client.post(reverse("actividades:crear"), self.datos())
        self.assertRedirects(respuesta, reverse("actividades:lista"), fetch_redirect_response=False)
        registro = RegistroActividad.objects.get()
        self.assertEqual(registro.funcionario, self.delegada.perfil)
        self.assertEqual(registro.registrado_por, self.delegada)


class PruebasAvisosPanel(BaseSeguimiento):

    def test_CP_REV_018_panel_avisa_lo_asignado(self):
        """CP-REV-018: hitos a cargo y actividades cargadas a su nombre."""
        self.client.force_login(self.ana)
        panel = reverse("seguridad:panel_administrativo")
        self.assertNotContains(self.client.get(panel), "Asignado a usted")

        Hito.objects.create(
            nombre="Operativo de salud en la sede", delegacion=self.centro,
            responsable=self.ana, fecha_programada=date(2026, 11, 20), creado_por=self.delegada,
        )
        self.registro(self.ana, registrado_por=self.delegada)

        respuesta = self.client.get(panel)
        self.assertContains(respuesta, "Asignado a usted")
        self.assertContains(respuesta, "Operativo de salud en la sede")
        self.assertContains(respuesta, "Se registró <strong>1</strong> actividad")

        # Otro funcionario de la misma delegación no ve ese aviso.
        self.client.force_login(self.beto)
        self.assertNotContains(self.client.get(panel), "Asignado a usted")

    def test_CP_JOS_003_panel_notifica_cargas_de_administrador_y_supervisor(self):
        """
        CP-JOS-003: el panel informa correctamente las actividades
        cargadas por administradores y supervisores, en singular y plural.
        """

        panel = reverse("seguridad:panel_administrativo")

        self.registro(
            self.ana,
            registrado_por=self.admin,
        )

        self.client.force_login(self.ana)

        respuesta = self.client.get(panel)

        self.assertEqual(respuesta.status_code, 200)

        self.assertContains(
            respuesta,
            "Se registró <strong>1</strong> actividad",
        )

        self.assertNotContains(
            respuesta,
            "Su Supervisor cargó",
        )

        self.registro(
            self.ana,
            registrado_por=self.delegada,
        )

        respuesta = self.client.get(panel)

        self.assertContains(
            respuesta,
            "Se registraron <strong>2</strong> actividades",
        )

        self.assertEqual(
            respuesta.context["actividades_cargadas_por_otros"],
            2,
        )

        self.client.force_login(self.beto)

        respuesta = self.client.get(panel)

        self.assertNotContains(
            respuesta,
            "Asignado a usted",
        )
