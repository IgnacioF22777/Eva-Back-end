"""CP-E2E-020 a CP-E2E-026: registro de actividades y tubo de seguimiento."""

import tempfile
from pathlib import Path

from django.test import override_settings

from actividadesAPP.models import RegistroActividad

from .base import Keys, PruebaNavegador
from .datos import (
    RUT_ADMINISTRATIVO,
    RUT_VECINA_CENTRO,
    RUT_VECINO_PAMPA,
    crear_equipo,
    crear_operacion,
)


class PruebasActividades(PruebaNavegador):

    def setUp(self):
        super().setUp()
        self.equipo = crear_equipo()
        crear_operacion(self.equipo)
        self.iniciar_sesion(RUT_ADMINISTRATIVO)
        self.esperar_ruta("/seguridad/panel/administrativo/")

    def test_cp_e2e_020_registrar_una_actividad_desde_el_formulario(self):
        self.ir("/actividades/nueva/")
        self.elegir("actividad", "Taller comunitario")
        self.escribir("nombre_usuario", "Rosa Tapia")
        self.escribir("telefono_usuario", "945678123")
        self.escribir("detalle", "Taller de reciclaje en la junta de vecinos")

        self.enviar("detalle")

        self.esperar_ruta("/actividades/")
        aviso = self.visible(".alert-success, .alert-warning").text
        self.assertRegex(aviso, r"Actividad \S+ (registrada|guardada)")
        registro = RegistroActividad.objects.get(nombre_usuario="Rosa Tapia")
        self.assertIn(registro.codigo, aviso)
        self.assertIn(registro.codigo, self.texto("body"))
        self.assertEqual(registro.funcionario, self.equipo.administrativo.perfil)
        self.assertEqual(registro.registrado_por, self.equipo.administrativo)

    def test_cp_e2e_021_contador_de_caracteres_y_limite_del_detalle(self):
        self.ir("/actividades/nueva/")

        detalle = self.escribir("detalle", "Entrega de")
        contador = self.siguiente(detalle)
        self.assertEqual(contador.text, "10 / 1000 caracteres")

        # El navegador no deja escribir más de 1.000 caracteres.
        self.navegador.execute_script(
            "arguments[0].value = 'x'.repeat(995);"
            "arguments[0].dispatchEvent(new Event('input'));",
            detalle,
        )
        detalle.send_keys("1234567890")
        self.assertEqual(len(detalle.get_attribute("value")), 1000)
        self.assertEqual(contador.text, "1000 / 1000 caracteres")

    def test_cp_e2e_022_el_rut_de_un_vecino_registrado_completa_sus_datos(self):
        self.ir("/actividades/nueva/")

        rut = self.escribir("rut_usuario", RUT_VECINA_CENTRO)
        rut.send_keys(Keys.TAB)  # sale del campo RUT

        self.esperar(lambda navegador: self.valor("nombre_usuario") == "María Rojas")
        self.assertEqual(self.valor("telefono_usuario"), "912345678")
        self.assertIn("Datos completados automáticamente", self.siguiente(rut).text)

    def test_cp_e2e_023_el_autocompletado_no_borra_lo_ya_escrito(self):
        self.ir("/actividades/nueva/")
        self.escribir("nombre_usuario", "Nombre escrito a mano")

        self.escribir("rut_usuario", RUT_VECINA_CENTRO)
        self.campo("rut_usuario").send_keys(Keys.TAB)

        self.esperar(lambda navegador: self.valor("telefono_usuario") == "912345678")
        self.assertEqual(self.valor("nombre_usuario"), "Nombre escrito a mano")

    def test_cp_e2e_024_no_revela_vecinos_de_otra_delegacion(self):
        self.ir("/actividades/nueva/")

        rut = self.escribir("rut_usuario", RUT_VECINO_PAMPA)
        self.campo("rut_usuario").send_keys(Keys.TAB)

        aviso = self.siguiente(rut)
        self.esperar(lambda navegador: "RUT no registrado en Vecinos" in aviso.text)
        self.assertEqual(self.valor("nombre_usuario"), "")
        self.assertEqual(self.valor("telefono_usuario"), "")

    def test_cp_e2e_025_busqueda_en_vivo_del_tubo_sin_recargar_la_pagina(self):
        self.ir("/actividades/tubo/")
        self.esperar_texto("#filas-tubo", "María Rojas")
        self.assertIn("Pedro Soto", self.texto("#filas-tubo"))
        # Si la página se recargara, esta marca desaparecería.
        self.navegador.execute_script("window.sinRecargar = true;")

        self.campo("q").send_keys("Rojas")

        self.esperar(lambda navegador: "Pedro Soto" not in self.texto("#filas-tubo"))
        self.assertIn("María Rojas", self.texto("#filas-tubo"))
        self.assertTrue(self.navegador.execute_script("return window.sinRecargar === true;"))
        self.assertIn("q=Rojas", self.navegador.current_url)

    def test_cp_e2e_026_evidencia_con_formato_no_permitido_se_rechaza(self):
        with tempfile.TemporaryDirectory() as carpeta, override_settings(MEDIA_ROOT=carpeta):
            archivo = Path(carpeta) / "notas.txt"
            archivo.write_text("no es una evidencia válida", encoding="utf-8")
            self.ir("/actividades/nueva/")
            self.elegir("actividad", "Visita a terreno")
            self.escribir("nombre_usuario", "Luis Araya")
            self.escribir("telefono_usuario", "956781234")
            self.campo("evidencia").send_keys(str(archivo))

            self.enviar("detalle")

            self.assertEqual(self.ruta_actual(), "/actividades/nueva/")
            self.assertIn("PDF, JPG o PNG", self.texto("body"))
            self.assertFalse(
                RegistroActividad.objects.filter(nombre_usuario="Luis Araya").exists()
            )
