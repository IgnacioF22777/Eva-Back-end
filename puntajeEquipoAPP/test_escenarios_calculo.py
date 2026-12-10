"""
SGR - EVA 4
Validación de cálculos e indicadores con escenarios de resultado conocido.

Responsable: Ignacio Figueroa (calidad del software).
Casos CP-IGN-048 a CP-IGN-066.

Cada escenario se calculó a mano antes de escribir la prueba; el
resultado esperado de la docstring es el de la planilla de escenarios
del informe (docs/pruebas/escenarios_calculo_eva4.xlsx).

Período de prueba: lunes 02-11-2026 a viernes 27-11-2026, 20 días
hábiles sin feriados. «Hoy» es el miércoles 18-11-2026: van 13 de 20
días hábiles, así que el objetivo al día es 65 % y el umbral del
naranjo es 0,6 × 65 = 39 puntos.

Metas del cargo «Gestor de escenarios» (ponderación total 100):
    Talleres                 10 en el período    50 %
    Visitas                  20 en el período    30 %
    Soluciones del tubo      80 % de ingresos    20 %
"""

import shutil
import tempfile
from datetime import date, datetime
from decimal import Decimal
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from actividadesAPP.models import RegistroActividad
from actividadesAPP.puntajes import (
    CODIGO_EMERGENCIA,
    CODIGO_SOLUCIONES_TUBO,
    dias_ausencia_en_periodo,
    obtener_dias_periodo,
    obtener_mi_matriz,
)
from actividadesAPP.resumen_ingresos import obtener_resumen_ingresos
from delegacionesAPP.models import Delegacion
from matrizAPP.models import AjusteDesempeno, Ausencia, ConfiguracionMatriz
from seguridadAPP.models import Cargo, PerfilUsuario
from seguridadAPP.perfiles import ADMINISTRATIVO, SUPERVISOR
from seguridadAPP.roles import sincronizar_roles
from sgr_maestrosAPP.feriados import feriados_del_anio
from sgr_maestrosAPP.models import CatalogoActividad, Meta, Periodo
from tubo_gestionAPP.tests import CLAVE

from .calculo import NARANJO, ROJO, SIN_METAS, VERDE, calcular_resumen_equipo
from .tests import rut_valido


ZONA = ZoneInfo("America/Santiago")
HOY = datetime(2026, 11, 18, 12, 0, tzinfo=ZONA)
FECHA_REFERENCIA = HOY.date()
DIA_DENTRO = date(2026, 11, 10)
DIA_FUERA = date(2026, 10, 30)
CARPETA_MEDIA = tempfile.mkdtemp(prefix="sgr_escenarios_")


def d(valor):
    return Decimal(valor)


@override_settings(MEDIA_ROOT=CARPETA_MEDIA)
class BaseEscenarios(TestCase):

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(CARPETA_MEDIA, ignore_errors=True)

    @classmethod
    def setUpTestData(cls):
        sincronizar_roles()

        cls.centro = cls.delegacion("Centro Escenarios", 1)
        cls.pampa = cls.delegacion("Pampa Escenarios", 2)

        cls.periodo = Periodo.objects.create(
            codigo="PER-IGN-NOV", nombre="Noviembre de escenarios",
            fecha_inicio=date(2026, 11, 2), fecha_fin=date(2026, 11, 27),
        )

        cls.taller = cls.catalogo("IGN-TALLER", "Taller")
        cls.visita = cls.catalogo("IGN-VISITA", "Visita")
        cls.derivacion = cls.catalogo("IGN-DERIVA", "Derivación al tubo")
        cls.tubo = cls.catalogo(CODIGO_SOLUCIONES_TUBO, "Soluciones de ingresos al tubo")
        cls.emergencia = cls.catalogo(CODIGO_EMERGENCIA, "Emergencias")

        cls.cargo = Cargo.objects.create(nombre="Gestor de escenarios")
        cls.meta(cls.cargo, "IGN-M1", cls.taller, "10.00", "50.00")
        cls.meta(cls.cargo, "IGN-M2", cls.visita, "20.00", "30.00")
        cls.meta(cls.cargo, "IGN-M3", cls.tubo, "0.80", "20.00")

        # Cargo para el redondeo: tres metas de 3 con ponderaciones que
        # no se dividen en partes iguales (33,33 + 33,33 + 33,34).
        cls.cargo_redondeo = Cargo.objects.create(nombre="Cargo de redondeo")
        cls.r1 = cls.catalogo("IGN-R1", "Redondeo 1")
        cls.r2 = cls.catalogo("IGN-R2", "Redondeo 2")
        cls.r3 = cls.catalogo("IGN-R3", "Redondeo 3")
        cls.meta(cls.cargo_redondeo, "IGN-R1", cls.r1, "3.00", "33.33")
        cls.meta(cls.cargo_redondeo, "IGN-R2", cls.r2, "3.00", "33.33")
        cls.meta(cls.cargo_redondeo, "IGN-R3", cls.r3, "3.00", "33.34")

        cls.cargo_emergencia = Cargo.objects.create(nombre="Cargo de emergencias")
        cls.meta(cls.cargo_emergencia, "IGN-E1", cls.emergencia, "1.00", "100.00")

        cls.numero = 17000000
        cls.delegado = cls.funcionario("deleg", "Delia", "Delegada", SUPERVISOR, cls.centro, None)
        cls.ana = cls.funcionario("ana", "Ana", "Tipo", ADMINISTRATIVO, cls.centro, cls.cargo)
        cls.beto = cls.funcionario("beto", "Beto", "Vacaciones", ADMINISTRATIVO, cls.centro, cls.cargo)
        cls.carla = cls.funcionario("carla", "Carla", "Felicitada", ADMINISTRATIVO, cls.centro, cls.cargo)
        cls.diego = cls.funcionario("diego", "Diego", "Tope", ADMINISTRATIVO, cls.centro, cls.cargo)
        cls.elena = cls.funcionario("elena", "Elena", "Reclamo", ADMINISTRATIVO, cls.centro, cls.cargo)
        cls.fabian = cls.funcionario("fabian", "Fabián", "Borde", ADMINISTRATIVO, cls.centro, cls.cargo)
        cls.gabi = cls.funcionario("gabi", "Gabriela", "Bajo", ADMINISTRATIVO, cls.centro, cls.cargo)
        cls.hugo = cls.funcionario("hugo", "Hugo", "Sin Cargo", ADMINISTRATIVO, cls.centro, None)
        # Delegación aparte: no entran al promedio del equipo Centro.
        cls.iris = cls.funcionario("iris", "Iris", "Redondeo", ADMINISTRATIVO, cls.pampa, cls.cargo_redondeo)
        cls.julia = cls.funcionario("julia", "Julia", "Emergencias", ADMINISTRATIVO, cls.pampa, cls.cargo_emergencia)
        cls.kevin = cls.funcionario("kevin", "Kevin", "Licencia", ADMINISTRATIVO, cls.pampa, cls.cargo)
        cls.delegada_pampa = cls.funcionario("delpampa", "Dora", "Pampa", SUPERVISOR, cls.pampa, None)

        with patch("django.utils.timezone.now", return_value=HOY):
            cls.cargar_escenarios()

    # ------------------------------------------------------------
    # Creación de datos
    # ------------------------------------------------------------

    @classmethod
    def delegacion(cls, nombre, numero):
        return Delegacion.objects.create(
            nombre=nombre, direccion="Dir", encargado=f"Delegado {nombre}",
            email=f"escenarios{numero}@laserena.cl",
            telefono=f"51200010{numero}", celular=f"91200010{numero}",
        )

    @classmethod
    def catalogo(cls, codigo, nombre):
        actividad, _ = CatalogoActividad.objects.get_or_create(
            codigo=codigo, defaults={"nombre": nombre, "tipo_gestion": "EJECUCION"},
        )
        return actividad

    @classmethod
    def meta(cls, cargo, codigo, actividad, objetivo, ponderacion):
        return Meta.objects.create(
            codigo=codigo, nombre=codigo, periodo=cls.periodo, actividad=actividad,
            cargo=cargo, valor_objetivo=d(objetivo), ponderacion=d(ponderacion),
        )

    @classmethod
    def funcionario(cls, usuario, nombre, apellido, rol, delegacion, cargo):
        from django.contrib.auth import get_user_model

        cls.numero += 1
        user = get_user_model().objects.create_user(
            username=usuario, first_name=nombre, last_name=apellido, password=CLAVE,
        )
        user.groups.add(Group.objects.get(name=rol))
        return PerfilUsuario.objects.create(
            usuario=user, rut=rut_valido(cls.numero), delegacion=delegacion, cargo=cargo,
        )

    @classmethod
    def registrar(cls, funcionario, actividad, veces=1, fecha=DIA_DENTRO,
                  estado=RegistroActividad.APROBADA, puntua=True, activo=True,
                  estado_tubo=None):
        # Se insertan directo en la base (sin save()): estas pruebas validan
        # el cálculo, no las reglas de ingreso (semana cerrada, máximo diario).
        extra = {"ingresa_tubo": True, "estado_tubo": estado_tubo} if estado_tubo else {}
        RegistroActividad.objects.bulk_create(
            RegistroActividad(
                funcionario=funcionario, actividad=actividad, fecha_actividad=fecha,
                solicitante_tipo="VECINO", nombre_usuario="Vecina de prueba",
                telefono_usuario="987654321", estado_verificacion=estado,
                puntua=puntua, activo=activo, fecha_ingreso=HOY, **extra,
            )
            for _ in range(veces)
        )

    @classmethod
    def ausencia(cls, perfil, inicio, fin, registra):
        ausencia = Ausencia(
            funcionario=perfil.usuario, tipo="VACACIONES",
            fecha_inicio=inicio, fecha_fin=fin, registrado_por=registra.usuario,
        )
        ausencia.full_clean()
        ausencia.save()
        return ausencia

    @classmethod
    def ajuste(cls, perfil, tipo, fecha=DIA_DENTRO, activo=True):
        return AjusteDesempeno.objects.create(
            tipo=tipo, funcionario=perfil.usuario, fecha=fecha,
            medio="CORREO_DELEGADO", remitente_nombre="Vecina", remitente_contacto="912345678",
            descripcion="Escenario de prueba",
            respaldo=SimpleUploadedFile("respaldo.png", b"imagen", content_type="image/png"),
            registrado_por=cls.delegado.usuario, activo=activo,
        )

    @classmethod
    def cargar_escenarios(cls):
        R = RegistroActividad
        FEL, REC = AjusteDesempeno.FELICITACION, AjusteDesempeno.RECLAMO

        # E1 Ana: 8/10 talleres, 25/20 visitas (tope), tubo 6 de 10.
        cls.registrar(cls.ana, cls.taller, 8)
        cls.registrar(cls.ana, cls.visita, 25)
        cls.registrar(cls.ana, cls.derivacion, 6, estado_tubo=R.TUBO_SOLUCIONADO)
        cls.registrar(cls.ana, cls.derivacion, 2, estado_tubo=R.TUBO_EN_PROCESO)
        cls.registrar(cls.ana, cls.derivacion, 2, estado_tubo=R.TUBO_DERIVADO)
        # Talleres que NO deben sumar a la meta.
        cls.registrar(cls.ana, cls.taller, 3, estado=R.PENDIENTE)
        cls.registrar(cls.ana, cls.taller, 2, estado=R.RECHAZADA)
        cls.registrar(cls.ana, cls.taller, 1, activo=False)
        cls.registrar(cls.ana, cls.taller, 1, fecha=DIA_FUERA)
        cls.registrar(cls.ana, cls.taller, 1, puntua=False)

        # E2 Beto: vacaciones lunes 9 a viernes 13 (5 días hábiles).
        cls.registrar(cls.beto, cls.taller, 6)
        cls.registrar(cls.beto, cls.visita, 15)
        cls.ausencia(cls.beto, date(2026, 11, 9), date(2026, 11, 13), cls.delegado)

        # E3 Carla: 100 base + 1 felicitación; otra fuera del período y
        # un reclamo anulado no cuentan.
        cls.cargar_cien(cls.carla)
        cls.ajuste(cls.carla, FEL)
        cls.ajuste(cls.carla, FEL, fecha=DIA_FUERA)
        cls.ajuste(cls.carla, REC, activo=False)

        # E4 Diego: 100 base + 3 felicitaciones -> tope 120.
        cls.cargar_cien(cls.diego)
        for _ in range(3):
            cls.ajuste(cls.diego, FEL)

        # E5 Elena: 16 base − 1 reclamo (20) -> nunca bajo 0.
        cls.registrar(cls.elena, cls.taller, 2)
        cls.registrar(cls.elena, cls.visita, 4)
        cls.ajuste(cls.elena, REC)

        # E6 Fabián: exactamente 39,00 (borde del naranjo).
        cls.registrar(cls.fabian, cls.taller, 6)
        cls.registrar(cls.fabian, cls.visita, 6)

        # E7 Gabriela: 37,50 (bajo el borde).
        cls.registrar(cls.gabi, cls.taller, 6)
        cls.registrar(cls.gabi, cls.visita, 5)

        # E8 Hugo: sin cargo y con actividades -> «Sin metas».
        cls.registrar(cls.hugo, cls.taller, 4)

        # E9 Iris: 1 de 3 en cada meta.
        for actividad in (cls.r1, cls.r2, cls.r3):
            cls.registrar(cls.iris, actividad, 1)

        # E10 Julia: meta de emergencias sin ninguna emergencia.

        # E11 Kevin: licencia el período completo, con actividades.
        cls.registrar(cls.kevin, cls.taller, 3)
        cls.ausencia(cls.kevin, date(2026, 11, 2), date(2026, 11, 27), cls.delegada_pampa)

    @classmethod
    def cargar_cien(cls, perfil):
        cls.registrar(perfil, cls.taller, 10)
        cls.registrar(perfil, cls.visita, 20)
        cls.registrar(perfil, cls.derivacion, 4, estado_tubo=RegistroActividad.TUBO_SOLUCIONADO)
        cls.registrar(perfil, cls.derivacion, 1, estado_tubo=RegistroActividad.TUBO_EN_PROCESO)

    # ------------------------------------------------------------
    # Ayudas para las pruebas
    # ------------------------------------------------------------

    def matriz(self, perfil):
        return obtener_mi_matriz(
            perfil, self.periodo, dias_ausencia=dias_ausencia_en_periodo(perfil, self.periodo),
        )

    def items(self, perfil):
        return {item["actividad"].codigo: item for item in self.matriz(perfil)["items"]}

    def equipo(self, delegacion):
        funcionarios = PerfilUsuario.objects.filter(
            delegacion=delegacion, usuario__groups__name=ADMINISTRATIVO,
        ).select_related("usuario", "cargo")
        return calcular_resumen_equipo(funcionarios, self.periodo, FECHA_REFERENCIA)

    def fila(self, resumen, perfil):
        return next(fila for fila in resumen.filas if fila.funcionario.pk == perfil.pk)


# ============================================================
# MATRIZ INDIVIDUAL
# ============================================================

class EscenariosMatrizIndividual(BaseEscenarios):

    def test_CP_IGN_048_periodo_de_20_dias_habiles(self):
        """CP-IGN-048: el período 02-11 al 27-11-2026 tiene 20 días hábiles (4 semanas, sin feriados)."""
        self.assertEqual(obtener_dias_periodo(self.periodo), 20)

    def test_CP_IGN_049_funcionaria_tipo(self):
        """CP-IGN-049: talleres 8/10 = 80 % → 40; visitas 25/20 = 125 % → tope 120 % → 36; tubo 6/10 = 60 % de 80 % = 75 % → 15. Total 91,00."""
        items = self.items(self.ana)
        esperado = {
            "IGN-TALLER": (8, d("80.00"), d("40.00")),
            "IGN-VISITA": (25, d("120.00"), d("36.00")),
            CODIGO_SOLUCIONES_TUBO: (6, d("75.00"), d("15.00")),
        }
        for codigo, (avance, cumplimiento, puntaje) in esperado.items():
            with self.subTest(meta=codigo):
                self.assertEqual(items[codigo]["avance"], avance)
                self.assertEqual(items[codigo]["cumplimiento"], cumplimiento)
                self.assertEqual(items[codigo]["puntaje"], puntaje)

        matriz = self.matriz(self.ana)
        self.assertEqual(matriz["ponderacion_total"], d("100.00"))
        self.assertEqual(matriz["puntaje_total"], d("91.00"))
        self.assertEqual(matriz["puntaje_final"], d("91.00"))

    def test_CP_IGN_050_solo_suman_aprobadas_vigentes_del_periodo(self):
        """CP-IGN-050: no suman a la meta los talleres pendientes (3), rechazados (2), anulados (1), fuera del período (1) ni sin puntaje (1): el avance sigue en 8."""
        self.assertEqual(self.items(self.ana)["IGN-TALLER"]["avance"], 8)

    def test_CP_IGN_051_tubo_cuenta_todos_los_estados(self):
        """CP-IGN-051: el tubo considera los 10 ingresos (6 solucionados, 2 en proceso, 2 derivados) y muestra 10 ingresos en la fila de la meta."""
        item = self.items(self.ana)[CODIGO_SOLUCIONES_TUBO]
        self.assertEqual(item["ingresos_tubo"], 10)
        self.assertTrue(item["automatica"])

    def test_CP_IGN_052_ausencias_ajustan_la_meta(self):
        """CP-IGN-052: 5 días de vacaciones de 20 → metas al 75 %: talleres 6/7,5 = 80 % → 40; visitas 15/15 = 100 % → 30; tubo sin ingresos → 0. Total 70,00."""
        self.assertEqual(dias_ausencia_en_periodo(self.beto, self.periodo), 5)
        items = self.items(self.beto)
        self.assertEqual(items["IGN-TALLER"]["objetivo_ajustado"], d("7.50"))
        self.assertEqual(items["IGN-TALLER"]["cumplimiento"], d("80.00"))
        self.assertEqual(items["IGN-VISITA"]["objetivo_ajustado"], d("15.00"))
        self.assertEqual(items["IGN-VISITA"]["cumplimiento"], d("100.00"))
        self.assertEqual(items[CODIGO_SOLUCIONES_TUBO]["cumplimiento"], d("0.00"))
        self.assertEqual(self.matriz(self.beto)["puntaje_final"], d("70.00"))

    def test_CP_IGN_053_felicitacion_suma_diez_puntos(self):
        """CP-IGN-053: 100 base + 1 felicitación (+10) = 110,00. No cuentan la felicitación fuera del período ni el reclamo anulado."""
        matriz = self.matriz(self.carla)
        self.assertEqual(matriz["puntaje_total"], d("100.00"))
        self.assertEqual((matriz["felicitaciones"], matriz["reclamos"]), (1, 0))
        self.assertEqual(matriz["puntaje_final"], d("110.00"))

    def test_CP_IGN_054_felicitaciones_respetan_el_tope(self):
        """CP-IGN-054: 100 base + 3 felicitaciones (+30) = 130 → tope 120,00."""
        self.assertEqual(self.matriz(self.diego)["puntaje_final"], d("120.00"))

    def test_CP_IGN_055_configuracion_sin_tope_para_felicitaciones(self):
        """CP-IGN-055: si el Administrador desactiva «limitar felicitaciones al tope», 100 + 30 = 130,00."""
        config = ConfiguracionMatriz.obtener()
        config.limitar_felicitaciones_al_tope = False
        config.save()
        self.assertEqual(self.matriz(self.diego)["puntaje_final"], d("130.00"))

    def test_CP_IGN_056_reclamo_nunca_deja_puntaje_negativo(self):
        """CP-IGN-056: 16 base (talleres 2/10 → 10; visitas 4/20 → 6) − 1 reclamo (20) = −4 → 0,00."""
        matriz = self.matriz(self.elena)
        self.assertEqual(matriz["puntaje_total"], d("16.00"))
        self.assertEqual(matriz["reclamos"], 1)
        self.assertEqual(matriz["puntaje_final"], d("0.00"))

    def test_CP_IGN_057_redondeo_a_dos_decimales(self):
        """CP-IGN-057: 1 de 3 en cada meta = 33,33 %; 33,33 % × 33,33 = 11,11 y 33,33 % × 33,34 = 11,11. Total 33,33 (el valor exacto es 33,333…)."""
        matriz = self.matriz(self.iris)
        for item in matriz["items"]:
            with self.subTest(meta=item["actividad"].codigo):
                self.assertEqual(item["cumplimiento"], d("33.33"))
                self.assertEqual(item["puntaje"], d("11.11"))
        self.assertEqual(matriz["ponderacion_total"], d("100.00"))
        self.assertEqual(matriz["puntaje_final"], d("33.33"))

    def test_CP_IGN_058_emergencias_sin_casos_cumplen_cien(self):
        """CP-IGN-058: la meta de emergencias es «meta igual al avance»: con 0 emergencias cumple 100 % y aporta su ponderación completa (comportamiento actual, ver observación O-02)."""
        item = self.items(self.julia)[CODIGO_EMERGENCIA]
        self.assertEqual(item["avance"], 0)
        self.assertEqual(item["cumplimiento"], d("100.00"))
        self.assertEqual(self.matriz(self.julia)["puntaje_final"], d("100.00"))

    def test_CP_IGN_059_licencia_todo_el_periodo(self):
        """CP-IGN-059: con licencia los 20 días, la meta ajustada queda en 0 y el puntaje en 0,00 aunque registre actividades (comportamiento actual, ver observación O-03)."""
        self.assertEqual(dias_ausencia_en_periodo(self.kevin, self.periodo), 20)
        items = self.items(self.kevin)
        self.assertEqual(items["IGN-TALLER"]["objetivo_ajustado"], d("0.00"))
        self.assertEqual(self.matriz(self.kevin)["puntaje_final"], d("0.00"))

    def test_CP_IGN_060_pantalla_mi_matriz_usa_las_ausencias(self):
        """CP-IGN-060: la pantalla «Mi matriz» de Beto muestra el mismo 70,00 del cálculo (descuenta sus 5 días de vacaciones)."""
        self.client.force_login(self.beto.usuario)
        with patch("django.utils.timezone.now", return_value=HOY):
            respuesta = self.client.get(reverse("actividades:matriz"), {"periodo": self.periodo.pk})
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context["matriz"]["dias_ausencia"], 5)
        self.assertEqual(respuesta.context["matriz"]["puntaje_final"], d("70.00"))


# ============================================================
# EQUIPO Y SEMÁFORO
# ============================================================

class EscenariosEquipo(BaseEscenarios):

    def test_CP_IGN_061_objetivo_al_dia(self):
        """CP-IGN-061: al 18-11 van 13 de 20 días hábiles → objetivo al día 65,00 %."""
        resumen = self.equipo(self.centro)
        self.assertEqual((resumen.dias_pasados, resumen.dias_periodo), (13, 20))
        self.assertEqual(resumen.objetivo, d("65.00"))

    def test_CP_IGN_062_semaforo_por_funcionario(self):
        """CP-IGN-062: con objetivo 65 y umbral 39: 91, 70, 110 y 120 → verde; 39,00 → naranjo (borde incluido); 37,50 y 0 → rojo; sin cargo → sin metas."""
        resumen = self.equipo(self.centro)
        esperado = {
            self.ana: (d("91.00"), VERDE),
            self.beto: (d("70.00"), VERDE),
            self.carla: (d("110.00"), VERDE),
            self.diego: (d("120.00"), VERDE),
            self.fabian: (d("39.00"), NARANJO),
            self.gabi: (d("37.50"), ROJO),
            self.elena: (d("0.00"), ROJO),
            self.hugo: (d("0.00"), SIN_METAS),
        }
        for perfil, (puntaje, color) in esperado.items():
            with self.subTest(funcionario=perfil.usuario.username):
                fila = self.fila(resumen, perfil)
                self.assertEqual(fila.puntaje, puntaje)
                self.assertEqual(fila.semaforo, color)

    def test_CP_IGN_063_promedio_del_equipo(self):
        """CP-IGN-063: promedio de los 7 con metas = (91 + 70 + 110 + 120 + 39 + 37,5 + 0) / 7 = 66,79 → verde; Hugo (sin metas) no cuenta."""
        resumen = self.equipo(self.centro)
        self.assertEqual(len(resumen.filas), 8)
        self.assertEqual(len(resumen.filas_con_metas), 7)
        self.assertEqual(resumen.puntaje_promedio, d("66.79"))
        self.assertEqual(resumen.semaforo, VERDE)
        conteo = {item["clave"]: item["total"] for item in resumen.conteo_semaforo}
        self.assertEqual(conteo, {VERDE: 4, NARANJO: 1, ROJO: 2, SIN_METAS: 1})

    def test_CP_IGN_064_orden_de_la_tabla(self):
        """CP-IGN-064: la tabla queda de mayor a menor puntaje y los sin metas al final."""
        nombres = [fila.funcionario.usuario.username for fila in self.equipo(self.centro).filas]
        self.assertEqual(nombres, ["diego", "carla", "ana", "beto", "fabian", "gabi", "elena", "hugo"])

    def test_CP_IGN_065_ingresos_y_promedio_diario(self):
        """CP-IGN-065: Ana tiene 50 ingresos vigentes en el período (43 que suman + 7 que no), 49 con puntaje, en 13 días hábiles → 3,85 ingresos diarios."""
        resumen = obtener_resumen_ingresos(
            funcionario=self.ana, periodo=self.periodo, fecha_referencia=FECHA_REFERENCIA,
        )
        self.assertEqual(resumen["total_ingresos"], 50)
        self.assertEqual(resumen["ingresos_con_puntaje"], 49)
        self.assertEqual(resumen["dias_computables"], 13)
        self.assertEqual(resumen["promedio_diario"], d("3.85"))


# ============================================================
# DÍAS HÁBILES Y FERIADOS
# ============================================================

class EscenariosFeriados(TestCase):

    def test_CP_IGN_066_feriados_y_dias_del_t4_2026(self):
        """CP-IGN-066: Semana Santa 2026 cae el 3 y 4 de abril; el T4 2026 tiene 66 días de lunes a viernes menos 8-dic y 25-dic = 64 (no descuenta el 12-oct, ver hallazgo H-12)."""
        feriados = feriados_del_anio(2026)
        self.assertIn(date(2026, 4, 3), feriados)
        self.assertIn(date(2026, 4, 4), feriados)
        self.assertNotIn(date(2026, 10, 12), feriados)

        t4 = Periodo(fecha_inicio=date(2026, 10, 1), fecha_fin=date(2026, 12, 31))
        self.assertEqual(obtener_dias_periodo(t4), 64)
