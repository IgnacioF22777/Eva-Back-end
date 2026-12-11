"""CP-E2E-030 a CP-E2E-032: períodos (H-02: no se aceptan fechas que se cruzan)."""

from datetime import date

from sgr_maestrosAPP.models import Periodo

from .base import PruebaNavegador
from .datos import RUT_ADMINISTRADOR, RUT_SUPERVISOR, crear_equipo


class PruebasPeriodos(PruebaNavegador):

    def setUp(self):
        super().setUp()
        crear_equipo()
        Periodo.objects.create(
            codigo="ANUAL-2030",
            nombre="Año 2030",
            fecha_inicio=date(2030, 1, 1),
            fecha_fin=date(2030, 12, 31),
        )

    def crear_periodo(self, codigo, nombre, inicio, fin):
        self.ir("/maestros/periodos/nuevo/")
        self.escribir("codigo", codigo)
        self.escribir("nombre", nombre)
        self.poner_fecha("fecha_inicio", inicio)
        self.poner_fecha("fecha_fin", fin)
        self.enviar("codigo")

    def test_cp_e2e_030_administrador_crea_un_trimestre_dentro_del_anio(self):
        self.iniciar_sesion(RUT_ADMINISTRADOR)
        self.esperar_ruta("/seguridad/panel/administrador/")

        self.crear_periodo("T1-2030", "Primer trimestre 2030", date(2030, 1, 1), date(2030, 3, 31))

        self.esperar_ruta("/maestros/periodos/")
        self.assertIn("T1-2030", self.texto("body"))
        self.assertTrue(Periodo.objects.filter(codigo="T1-2030").exists())

    def test_cp_e2e_031_un_periodo_que_se_cruza_se_rechaza_con_un_mensaje(self):
        self.iniciar_sesion(RUT_ADMINISTRADOR)
        self.esperar_ruta("/seguridad/panel/administrador/")

        self.crear_periodo(
            "CRUCE-2030", "Cruza el cambio de año", date(2030, 11, 1), date(2031, 1, 31)
        )

        self.assertEqual(self.ruta_actual(), "/maestros/periodos/nuevo/")
        self.assertIn("Las fechas se cruzan con el período «ANUAL-2030»", self.texto("body"))
        self.assertFalse(Periodo.objects.filter(codigo="CRUCE-2030").exists())

    def test_cp_e2e_032_el_supervisor_ve_los_periodos_pero_no_puede_crearlos(self):
        self.iniciar_sesion(RUT_SUPERVISOR)
        self.esperar_ruta("/seguridad/panel/supervisor/")

        self.ir("/maestros/periodos/")
        self.assertIn("ANUAL-2030", self.texto("body"))
        enlaces = [enlace.get_attribute("href") or "" for enlace in self.elementos("a")]
        self.assertFalse(any(e.endswith("/maestros/periodos/nuevo/") for e in enlaces))

        self.ir("/maestros/periodos/nuevo/")
        self.assertIn("No tiene permisos para acceder a esta sección", self.texto("body"))
