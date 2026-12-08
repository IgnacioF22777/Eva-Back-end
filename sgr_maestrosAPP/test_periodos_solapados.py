"""
H-02 (revisión funcional EVA 4): períodos con fechas que se cruzan.

Antes se podía crear un período con las mismas fechas que otro; el
dashboard y «Mi matriz» pasaban a mostrar el nuevo (sin metas) y todos
los funcionarios quedaban «Sin metas». Ahora:

- Se rechazan las fechas repetidas y los cruces a medias.
- Se permite que un período quede completamente dentro de otro (el
  trimestre dentro del período anual, como en el servidor).
- Por defecto se muestra el más corto de los períodos vigentes.

Los ID CP-IGN-### corresponden al protocolo de pruebas del informe.
"""
from datetime import date, timedelta

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from seguridadAPP.perfiles import ADMINISTRADOR, ADMINISTRATIVO
from seguridadAPP.roles import sincronizar_roles
from puntajeEquipoAPP.views import elegir_periodo

from .forms import PeriodoForm
from .models import Periodo
from .tests import crear_usuario


def periodo(codigo, inicio, fin, **extra):
    return Periodo.objects.create(
        codigo=codigo, nombre=f"Período {codigo}", fecha_inicio=inicio, fecha_fin=fin, **extra
    )


def datos(codigo, inicio, fin):
    return {"codigo": codigo, "nombre": f"Período {codigo}", "fecha_inicio": inicio, "fecha_fin": fin}


class BasePeriodos(TestCase):

    @classmethod
    def setUpTestData(cls):
        sincronizar_roles()
        cls.admin = crear_usuario("11.111.111-1", "admin@laserena.cl", ADMINISTRADOR)

    def setUp(self):
        # La misma estructura que hay hoy en el servidor.
        self.anual = periodo("PER-2026", date(2026, 1, 1), date(2026, 12, 31))
        self.t3 = periodo("2026-T3", date(2026, 7, 1), date(2026, 9, 30))
        self.t4 = periodo("2026-T4", date(2026, 10, 1), date(2026, 12, 31))


class PruebasValidacionSolapamiento(BasePeriodos):

    def test_CP_IGN_027_mismas_fechas_se_rechaza(self):
        form = PeriodoForm(data=datos("T4-DUP", "2026-10-01", "2026-12-31"))
        self.assertFalse(form.is_valid())
        error = " ".join(form.non_field_errors())
        self.assertIn("2026-T4", error)
        self.assertIn("mismas fechas", error)

    def test_CP_IGN_028_cruce_a_medias_se_rechaza_y_nombra_el_periodo(self):
        form = PeriodoForm(data=datos("NOV-FEB", "2026-11-15", "2027-02-15"))
        self.assertFalse(form.is_valid())
        error = " ".join(form.non_field_errors())
        self.assertIn("2026-T4", error)
        self.assertIn("01/10/2026 al 31/12/2026", error)

    def test_CP_IGN_029_compartir_solo_un_dia_de_borde_es_cruce(self):
        form = PeriodoForm(data=datos("2027-T1", "2026-12-31", "2027-03-31"))
        self.assertFalse(form.is_valid())

    def test_CP_IGN_030_periodos_contiguos_se_permiten(self):
        form = PeriodoForm(data=datos("2027-T1", "2027-01-01", "2027-03-31"))
        self.assertTrue(form.is_valid(), form.errors)

    def test_CP_IGN_031_trimestre_dentro_del_periodo_anual_se_permite(self):
        form = PeriodoForm(data=datos("2026-T2", "2026-04-01", "2026-06-30"))
        self.assertTrue(form.is_valid(), form.errors)

    def test_CP_IGN_032_periodo_anual_que_contiene_trimestres_se_permite(self):
        Periodo.objects.all().delete()
        periodo("2027-T1", date(2027, 1, 1), date(2027, 3, 31))
        periodo("2027-T2", date(2027, 4, 1), date(2027, 6, 30))
        form = PeriodoForm(data=datos("PER-2027", "2027-01-01", "2027-12-31"))
        self.assertTrue(form.is_valid(), form.errors)

    def test_CP_IGN_033_dos_trimestres_dentro_del_anual_que_se_cruzan_se_rechazan(self):
        form = PeriodoForm(data=datos("T3-BIS", "2026-09-01", "2026-10-31"))
        self.assertFalse(form.is_valid())

    def test_CP_IGN_034_editar_sin_cambiar_fechas_no_choca_consigo_mismo(self):
        for existente in (self.anual, self.t3, self.t4):
            form = PeriodoForm(
                data=datos(existente.codigo, existente.fecha_inicio, existente.fecha_fin),
                instance=existente,
            )
            self.assertTrue(form.is_valid(), (existente.codigo, form.errors))

    def test_CP_IGN_035_editar_fechas_para_cruzarse_se_rechaza(self):
        form = PeriodoForm(data=datos("2026-T3", "2026-07-01", "2026-10-15"), instance=self.t3)
        self.assertFalse(form.is_valid())
        self.assertIn("2026-T4", " ".join(form.non_field_errors()))

    def test_CP_IGN_036_un_periodo_cerrado_tambien_cuenta(self):
        Periodo.objects.filter(pk=self.t3.pk).update(cerrado=True)
        form = PeriodoForm(data=datos("T3-DUP", "2026-07-01", "2026-09-30"))
        self.assertFalse(form.is_valid())

    def test_CP_IGN_037_el_modelo_valida_aunque_no_se_use_el_formulario(self):
        duplicado = Periodo(codigo="X", nombre="X", fecha_inicio=date(2026, 10, 1), fecha_fin=date(2026, 12, 31))
        with self.assertRaises(ValidationError):
            duplicado.full_clean()


class PruebasPantallaPeriodos(BasePeriodos):

    def setUp(self):
        super().setUp()
        self.client.force_login(self.admin)

    def test_CP_IGN_038_pantalla_muestra_el_error_y_no_guarda(self):
        respuesta = self.client.post(
            reverse("sgr_maestros:periodo_crear"), datos("T4-DUP", "2026-10-01", "2026-12-31")
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Ya existe el período «2026-T4» (01/10/2026 al 31/12/2026) con las mismas fechas")
        self.assertFalse(Periodo.objects.filter(codigo="T4-DUP").exists())

    def test_CP_IGN_039_periodo_anidado_se_guarda_con_aviso_informativo(self):
        respuesta = self.client.post(
            reverse("sgr_maestros:periodo_crear"), datos("2026-T2", "2026-04-01", "2026-06-30"), follow=True
        )
        self.assertTrue(Periodo.objects.filter(codigo="2026-T2").exists())
        avisos = [m for m in respuesta.context["messages"] if m.level == messages.INFO]
        self.assertEqual(len(avisos), 1)
        self.assertIn("queda dentro de PER-2026", str(avisos[0]))

    def test_CP_IGN_040_periodo_sin_relacion_no_muestra_aviso(self):
        respuesta = self.client.post(
            reverse("sgr_maestros:periodo_crear"), datos("2027-T1", "2027-01-01", "2027-03-31"), follow=True
        )
        self.assertTrue(Periodo.objects.filter(codigo="2027-T1").exists())
        self.assertFalse([m for m in respuesta.context["messages"] if m.level == messages.INFO])

    def test_CP_IGN_041_editar_el_periodo_anual_existente_sigue_funcionando(self):
        respuesta = self.client.post(
            reverse("sgr_maestros:periodo_editar", args=[self.anual.pk]),
            datos("PER-2026", "2026-01-01", "2026-12-31") | {"nombre": "Gestión anual 2026"},
        )
        self.assertEqual(respuesta.status_code, 302)
        self.anual.refresh_from_db()
        self.assertEqual(self.anual.nombre, "Gestión anual 2026")


class PruebasPeriodoVigente(TestCase):
    """El período por defecto es el más corto de los vigentes."""

    def test_CP_IGN_042_trimestre_antes_que_el_anual(self):
        anual = periodo("PER-2026", date(2026, 1, 1), date(2026, 12, 31))
        t4 = periodo("2026-T4", date(2026, 10, 1), date(2026, 12, 31))
        self.assertEqual(Periodo.vigente(date(2026, 12, 7)), t4)
        self.assertEqual(Periodo.vigente(date(2026, 5, 1)), anual)

    def test_CP_IGN_043_el_anual_creado_despues_no_desplaza_al_trimestre(self):
        """Antes ganaba el de pk mayor cuando ambos empezaban el mismo día."""
        t1 = periodo("2027-T1", date(2027, 1, 1), date(2027, 3, 31))
        periodo("PER-2027", date(2027, 1, 1), date(2027, 12, 31))
        self.assertEqual(Periodo.vigente(date(2027, 2, 10)), t1)

    def test_CP_IGN_044_sin_periodo_en_curso_se_usa_el_ultimo_iniciado(self):
        t4 = periodo("2026-T4", date(2026, 10, 1), date(2026, 12, 31))
        periodo("PER-2026", date(2026, 1, 1), date(2026, 12, 31))
        self.assertEqual(Periodo.vigente(date(2027, 1, 15)), t4)
        self.assertIsNone(Periodo.vigente(date(2025, 6, 1)))

    def test_CP_IGN_045_dashboard_usa_la_misma_regla(self):
        periodo("PER-2026", date(2026, 1, 1), date(2026, 12, 31))
        t4 = periodo("2026-T4", date(2026, 10, 1), date(2026, 12, 31))
        _, elegido = elegir_periodo("", date(2026, 12, 7))
        self.assertEqual(elegido, t4)


class PruebasMatrizPeriodoPorDefecto(TestCase):

    @classmethod
    def setUpTestData(cls):
        sincronizar_roles()
        cls.funcionario = crear_usuario("22.222.222-2", "func@laserena.cl", ADMINISTRATIVO)

    def test_CP_IGN_046_mi_matriz_muestra_el_trimestre_vigente(self):
        hoy = timezone.localdate()
        inicio_trimestre = date(hoy.year, 3 * ((hoy.month - 1) // 3) + 1, 1)
        fin_trimestre = (
            date(hoy.year, 12, 31) if inicio_trimestre.month == 10
            else date(hoy.year, inicio_trimestre.month + 3, 1) - timedelta(days=1)
        )
        trimestre = periodo("TRIM", inicio_trimestre, fin_trimestre)
        # El anual se crea DESPUÉS y empieza el mismo día en el primer trimestre.
        periodo("ANUAL", date(hoy.year, 1, 1), date(hoy.year, 12, 31))

        self.client.force_login(self.funcionario)
        respuesta = self.client.get(reverse("actividades:matriz"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.context["periodo"], trimestre)


class PruebasAPIPeriodosSolapados(APITestCase):

    @classmethod
    def setUpTestData(cls):
        sincronizar_roles()
        cls.admin = crear_usuario("11.111.111-1", "admin@laserena.cl", ADMINISTRADOR)

    def test_CP_IGN_047_api_rechaza_periodo_con_mismas_fechas(self):
        periodo("2026-T4", date(2026, 10, 1), date(2026, 12, 31))
        self.client.force_authenticate(user=self.admin)
        respuesta = self.client.post(
            "/api/periodos/", datos("T4-DUP", "2026-10-01", "2026-12-31"), format="json"
        )
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn("2026-T4", str(respuesta.data))
        self.assertFalse(Periodo.objects.filter(codigo="T4-DUP").exists())
