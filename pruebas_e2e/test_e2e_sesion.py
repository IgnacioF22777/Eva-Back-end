"""CP-E2E-001 a CP-E2E-006: inicio y cierre de sesión en un navegador real."""

from .base import PruebaNavegador
from .datos import CLAVE, CORREO_SUPERVISOR, RUT_ADMINISTRATIVO, crear_equipo


class PruebasSesion(PruebaNavegador):

    def setUp(self):
        super().setUp()
        self.equipo = crear_equipo()

    def test_cp_e2e_001_login_con_rut_lleva_al_panel_de_su_perfil(self):
        self.iniciar_sesion(RUT_ADMINISTRATIVO)

        self.esperar_ruta("/seguridad/panel/administrativo/")
        usuario = self.texto(".sgr-usuario")
        self.assertIn("Alicia Administrativa", usuario)
        self.assertIn("Perfil: Administrativo", usuario)
        self.assertEqual(self.errores_de_consola(), [])

    def test_cp_e2e_002_login_con_correo(self):
        self.iniciar_sesion(CORREO_SUPERVISOR)

        self.esperar_ruta("/seguridad/panel/supervisor/")
        self.assertIn("Perfil: Supervisor", self.texto(".sgr-usuario"))

    def test_cp_e2e_003_clave_incorrecta_muestra_el_error_y_no_abre_sesion(self):
        self.iniciar_sesion(RUT_ADMINISTRATIVO, clave="clave-incorrecta")

        self.assertEqual(self.ruta_actual(), "/seguridad/login/")
        self.assertIn(
            "RUT/correo o contraseña incorrectos", self.visible(".alert-danger").text
        )
        self.ir("/actividades/")
        self.esperar_ruta("/seguridad/login/")

    def test_cp_e2e_004_cerrar_sesion_corta_el_acceso(self):
        self.iniciar_sesion(RUT_ADMINISTRATIVO)
        self.esperar_ruta("/seguridad/panel/administrativo/")

        self.cerrar_sesion()

        self.esperar_ruta("/")
        self.assertIn("Iniciar sesión", self.texto(".sgr-barra-publica-enlaces"))
        self.ir("/actividades/")
        self.esperar_ruta("/seguridad/login/")
        self.assertIn("next=/actividades/", self.navegador.current_url)

    def test_cp_e2e_005_despues_del_login_vuelve_a_la_pagina_pedida(self):
        self.ir("/actividades/tubo/")
        self.esperar_ruta("/seguridad/login/")

        self.escribir("username", RUT_ADMINISTRATIVO)
        self.escribir("password", CLAVE)
        self.enviar("password")

        self.esperar_ruta("/actividades/tubo/")

    def test_cp_e2e_006_bloqueo_despues_de_cinco_intentos_fallidos(self):
        for _ in range(5):
            self.iniciar_sesion(RUT_ADMINISTRATIVO, clave="clave-incorrecta")

        # Mientras dure el bloqueo, tampoco entra con la clave correcta.
        self.iniciar_sesion(RUT_ADMINISTRATIVO)

        self.assertEqual(self.ruta_actual(), "/seguridad/login/")
        self.assertIn("Demasiados intentos fallidos", self.visible(".alert-danger").text)
