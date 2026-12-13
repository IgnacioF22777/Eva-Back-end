"""CP-E2E-010 a CP-E2E-014: menú y permisos de cada perfil, vistos en el navegador."""

from urllib.parse import urlparse

from .base import By, PruebaNavegador
from .datos import (
    RUT_ADMINISTRADOR,
    RUT_ADMINISTRATIVO,
    RUT_SUPERVISOR,
    crear_equipo,
    crear_operacion,
)

PERFILES = (
    ("Administrador", RUT_ADMINISTRADOR),
    ("Supervisor", RUT_SUPERVISOR),
    ("Administrativo", RUT_ADMINISTRATIVO),
)

SIN_PERMISO = "No tiene permisos para acceder a esta sección"


class PruebasPerfiles(PruebaNavegador):

    def setUp(self):
        super().setUp()
        self.equipo = crear_equipo()

    def entrar_como(self, perfil, rut):
        self.navegador.delete_all_cookies()
        self.iniciar_sesion(rut)
        self.esperar_ruta(f"/seguridad/panel/{perfil.lower()}/")

    def rutas_del_menu(self):
        return {
            urlparse(enlace.get_attribute("href")).path
            for enlace in self.elementos(".sgr-menu a.sgr-enlace")
        }

    def test_cp_e2e_010_cada_perfil_ve_solo_las_opciones_que_le_corresponden(self):
        esperado = {
            # perfil: (rutas que debe ver, rutas que no debe ver)
            "Administrador": (
                {"/seguridad/usuarios/", "/seguridad/roles/",
                 "/actividades/verificacion/", "/maestros/periodos/"},
                set(),
            ),
            "Supervisor": (
                {"/seguridad/usuarios/", "/actividades/verificacion/",
                 "/maestros/periodos/"},
                {"/seguridad/roles/"},
            ),
            "Administrativo": (
                {"/actividades/", "/actividades/tubo/", "/maestros/periodos/"},
                {"/seguridad/usuarios/", "/seguridad/roles/",
                 "/actividades/verificacion/"},
            ),
        }
        for perfil, rut in PERFILES:
            with self.subTest(perfil=perfil):
                self.entrar_como(perfil, rut)
                rutas = self.rutas_del_menu()
                debe_ver, no_debe_ver = esperado[perfil]
                self.assertEqual(debe_ver - rutas, set(), "faltan en el menú")
                self.assertEqual(no_debe_ver & rutas, set(), "sobran en el menú")

    def test_cp_e2e_011_una_direccion_sin_permiso_muestra_la_pagina_403(self):
        casos = (
            ("Administrativo", RUT_ADMINISTRATIVO,
             ("/seguridad/usuarios/", "/actividades/verificacion/",
              "/maestros/periodos/nuevo/")),
            # Desde la revisión de perfiles, el Supervisor no crea períodos.
            ("Supervisor", RUT_SUPERVISOR,
             ("/seguridad/roles/", "/maestros/periodos/nuevo/")),
        )
        for perfil, rut, rutas in casos:
            self.entrar_como(perfil, rut)
            for ruta in rutas:
                with self.subTest(perfil=perfil, ruta=ruta):
                    self.ir(ruta)
                    self.assertIn(SIN_PERMISO, self.texto("body"))

    def test_cp_e2e_012_el_menu_marca_la_pagina_actual_y_abre_su_grupo(self):
        self.entrar_como("Administrativo", RUT_ADMINISTRATIVO)

        # «Períodos» está en el grupo «Maestros», que empieza cerrado.
        self.ir("/maestros/periodos/")

        actual = self.elemento(".sgr-menu a.sgr-enlace[aria-current='page']")
        self.assertEqual(urlparse(actual.get_attribute("href")).path, "/maestros/periodos/")
        self.assertIn("activo", actual.get_attribute("class").split())
        self.assertEqual(len(self.elementos(".sgr-menu a.sgr-enlace.activo")), 1)
        grupo = actual.find_element(By.XPATH, "./ancestor::details")
        self.assertTrue(grupo.get_property("open"))
        self.assertTrue(actual.is_displayed())

    def test_cp_e2e_013_todas_las_paginas_del_menu_cargan_sin_errores(self):
        crear_operacion(self.equipo)
        for perfil, rut in PERFILES:
            with self.subTest(perfil=perfil):
                self.entrar_como(perfil, rut)
                rutas = sorted(self.rutas_del_menu())
                self.assertGreaterEqual(len(rutas), 8)
                self.errores_de_consola()

                problemas = []
                for ruta in rutas:
                    self.ir(ruta)
                    cuerpo = self.texto("body")
                    if self.ruta_actual() == "/seguridad/login/":
                        problemas.append(f"{ruta}: pidió iniciar sesión de nuevo")
                    elif "Server Error" in cuerpo or SIN_PERMISO in cuerpo:
                        problemas.append(f"{ruta}: {cuerpo[:150]!r}")
                    problemas += [f"{ruta}: {error}" for error in self.errores_de_consola()]

                self.assertEqual(problemas, [], "\n".join(problemas))

    def test_cp_e2e_014_en_el_celular_el_menu_se_abre_con_el_boton(self):
        self.entrar_como("Administrativo", RUT_ADMINISTRATIVO)
        self.navegador.set_window_size(390, 844)
        self.ir("/seguridad/panel/")

        menu = self.elemento("#menuLateral")
        self.assertFalse(menu.is_displayed())

        self.visible("button.sgr-boton-menu").click()
        self.esperar(lambda navegador: menu.is_displayed())
        enlace = menu.find_element(By.CSS_SELECTOR, "a.sgr-enlace[href='/actividades/tubo/']")
        self.esperar(lambda navegador: enlace.is_displayed())
        enlace.click()

        self.esperar_ruta("/actividades/tubo/")
