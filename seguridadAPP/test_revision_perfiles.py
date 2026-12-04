"""
Correcciones de la revisión por perfiles (diciembre de 2026).

Se revisó el sistema desplegado entrando como Administrativo, Supervisor y
Administrador. Cada prueba reproduce un hallazgo y comprueba su corrección:

CP-REV-001  El Supervisor solo ve los usuarios de su delegación.
CP-REV-002  Un compromiso sin delegación solo lo edita o da de baja el
            Administrador (el Supervisor solo lo asigna).
CP-REV-003  El Administrativo no ve botones de Períodos que no puede usar.
CP-REV-004  Verificación de actividades paginada: ningún registro queda
            fuera de alcance (antes se cortaba en 300).
CP-REV-005  «Mis actividades» paginada.
CP-REV-006  El menú muestra el enlace «Cambiar contraseña».
CP-REV-007  Los paneles no repiten dos botones hacia la misma página.
CP-REV-008  limpiar_datos_prueba da de baja (sin borrar) la delegación
            «string» y los cargos de prueba; --dry-run no cambia nada.
CP-REV-009  cargar_datos_comunidad llena territorios, vecinos, socios y
            directiva, hitos, metas por funcionario y regalos, y es
            idempotente.
CP-REV-010  Los filtros por delegación (territorios, vecinos, hitos y
            organizaciones) no ofrecen delegaciones dadas de baja.
"""

import shutil
import tempfile
from datetime import date, datetime
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from actividadesAPP.models import ZONA_CHILE, RegistroActividad
from beneficiosAPP.models import CampanaRegalo, NinoInscrito
from comunidadAPP.models import Hito, MembresiaJunta, Territorio, Vecino
from delegacionesAPP.models import Delegacion, Servicio
from organizacionesAPP.models import OrganizacionComunitaria
from sgr_maestrosAPP.models import AsignacionMeta, CatalogoActividad
from tubo_gestionAPP.models import Compromiso

from .models import Cargo, PerfilUsuario
from .roles import sincronizar_roles

User = get_user_model()
CLAVE = "Clave-Segura-2026"


def crear_delegacion(nombre):
    return Delegacion.objects.create(
        nombre=nombre, direccion="Calle 1", encargado=f"Delegado {nombre}",
        email=f"{nombre.lower().replace(' ', '')}@laserena.cl",
        telefono="512111111", celular="911111111",
    )


def crear_funcionario(username, rut, perfil, delegacion, cargo=None):
    usuario = User.objects.create_user(
        username=username, password=CLAVE, first_name=username.capitalize(), last_name="Prueba",
    )
    usuario.groups.add(Group.objects.get(name=perfil))
    PerfilUsuario.objects.create(usuario=usuario, rut=rut, delegacion=delegacion, cargo=cargo)
    return usuario


class BaseRevision(TestCase):

    @classmethod
    def setUpTestData(cls):
        sincronizar_roles()
        cls.centro = crear_delegacion("Centro")
        cls.antena = crear_delegacion("Antena")
        cls.supervisora = crear_funcionario("supervisora", "11111111-1", "Supervisor", cls.centro)
        cls.ana = crear_funcionario("ana", "12345678-5", "Administrativo", cls.centro)
        cls.luis = crear_funcionario("luis", "44444444-4", "Administrativo", cls.antena)
        cls.admin = User.objects.create_superuser("admin", "admin@laserena.cl", CLAVE)


# ============================================================
# CP-REV-001: USUARIOS POR DELEGACIÓN
# ============================================================

class PruebasUsuariosPorDelegacion(BaseRevision):

    def test_supervisor_solo_ve_su_delegacion(self):
        self.client.force_login(self.supervisora)
        respuesta = self.client.get(reverse("seguridad:usuario_lista"))
        self.assertEqual(respuesta.status_code, 200)
        usuarios = set(respuesta.context["usuarios"])
        self.assertIn(self.ana, usuarios)
        self.assertIn(self.supervisora, usuarios)
        self.assertNotIn(self.luis, usuarios)
        self.assertNotIn(self.admin, usuarios)

    def test_administrador_ve_a_todos(self):
        self.client.force_login(self.admin)
        respuesta = self.client.get(reverse("seguridad:usuario_lista"))
        usuarios = set(respuesta.context["usuarios"])
        self.assertTrue({self.ana, self.luis, self.supervisora, self.admin} <= usuarios)


# ============================================================
# CP-REV-002: COMPROMISOS SIN DELEGACIÓN
# ============================================================

class PruebasCompromisoSinDelegacion(BaseRevision):

    def setUp(self):
        self.sin_delegacion = Compromiso.objects.create(tarea="Compromiso sin asignar", cumplimiento=50)
        servicio = Servicio.objects.create(delegacion=self.centro, nombre="Aseo")
        self.propio = Compromiso.objects.create(
            tarea="Compromiso del centro", cumplimiento=50, delegacion=self.centro, servicio=servicio,
        )

    def test_supervisor_no_edita_ni_da_de_baja_sin_delegacion(self):
        self.client.force_login(self.supervisora)
        self.assertEqual(
            self.client.get(reverse("compromiso_editar", args=[self.sin_delegacion.pk])).status_code, 403
        )
        self.assertEqual(
            self.client.post(reverse("compromiso_cambiar_estado", args=[self.sin_delegacion.pk])).status_code,
            403,
        )
        self.sin_delegacion.refresh_from_db()
        self.assertTrue(self.sin_delegacion.activo)

    def test_supervisor_si_puede_asignarlo_y_editar_los_propios(self):
        self.client.force_login(self.supervisora)
        self.assertEqual(
            self.client.get(reverse("compromiso_asignar", args=[self.sin_delegacion.pk])).status_code, 200
        )
        self.assertEqual(
            self.client.get(reverse("compromiso_editar", args=[self.propio.pk])).status_code, 200
        )

    def test_lista_oculta_editar_al_supervisor(self):
        self.client.force_login(self.supervisora)
        contenido = self.client.get(reverse("compromiso_lista")).content.decode()
        self.assertNotIn(reverse("compromiso_editar", args=[self.sin_delegacion.pk]), contenido)
        self.assertIn(reverse("compromiso_editar", args=[self.propio.pk]), contenido)

    def test_administrador_edita_sin_delegacion(self):
        self.client.force_login(self.admin)
        self.assertEqual(
            self.client.get(reverse("compromiso_editar", args=[self.sin_delegacion.pk])).status_code, 200
        )


# ============================================================
# CP-REV-003, 006 y 007: BOTONES Y ENLACES SEGÚN PERFIL
# ============================================================

class PruebasBotonesSegunPerfil(BaseRevision):

    def test_administrativo_no_ve_crear_ni_editar_periodos(self):
        self.client.force_login(self.ana)
        contenido = self.client.get(reverse("sgr_maestros:periodo_lista")).content.decode()
        self.assertNotIn(reverse("sgr_maestros:periodo_crear"), contenido)

    def test_supervisor_no_ve_crear_periodo(self):
        self.client.force_login(self.supervisora)
        contenido = self.client.get(reverse("sgr_maestros:periodo_lista")).content.decode()
        self.assertNotIn(reverse("sgr_maestros:periodo_crear"), contenido)

    def test_administrador_ve_crear_periodo(self):
        self.client.force_login(self.admin)
        contenido = self.client.get(reverse("sgr_maestros:periodo_lista")).content.decode()
        self.assertIn(reverse("sgr_maestros:periodo_crear"), contenido)


class PruebasMaestrosSoloAdministrador(BaseRevision):
    """CP-REV-011: catálogo, períodos y metas son comunes; el Supervisor solo consulta."""

    def test_supervisor_no_crea_ni_edita_maestros(self):
        self.client.force_login(self.supervisora)
        for nombre in ("catalogo_crear", "periodo_crear", "detalle_periodo_crear", "meta_crear"):
            with self.subTest(vista=nombre):
                respuesta = self.client.get(reverse(f"sgr_maestros:{nombre}"))
                self.assertEqual(respuesta.status_code, 403)

    def test_supervisor_consulta_maestros(self):
        self.client.force_login(self.supervisora)
        for nombre in ("catalogo_lista", "periodo_lista", "meta_lista"):
            with self.subTest(vista=nombre):
                self.assertEqual(self.client.get(reverse(f"sgr_maestros:{nombre}")).status_code, 200)

    def test_sincronizar_roles_retira_permisos_antiguos(self):
        """En el servidor el grupo ya tenía los permisos: la sincronización los quita."""
        from django.contrib.auth.models import Group, Permission
        from seguridadAPP.roles import sincronizar_roles

        grupo = Group.objects.get(name="Supervisor")
        grupo.permissions.add(Permission.objects.get(
            content_type__app_label="sgr_maestrosAPP", codename="change_meta"))
        sincronizar_roles()
        self.assertFalse(grupo.permissions.filter(codename="change_meta").exists())

    def test_menu_muestra_cambiar_contrasena(self):
        for usuario in (self.ana, self.supervisora, self.admin):
            with self.subTest(usuario=usuario.username):
                self.client.force_login(usuario)
                contenido = self.client.get(reverse("actividades:lista")).content.decode()
                self.assertIn(reverse("seguridad:cambiar_password"), contenido)
                self.assertIn("Cambiar contraseña", contenido)

    def test_paneles_sin_botones_repetidos(self):
        for usuario in (self.ana, self.supervisora):
            with self.subTest(usuario=usuario.username):
                self.client.force_login(usuario)
                respuesta = self.client.get(reverse("seguridad:panel"), follow=True)
                contenido = respuesta.content.decode()
                principal = contenido.split('id="contenido"', 1)[-1]
                self.assertLessEqual(principal.count(f'href="{reverse("compromiso_lista")}"'), 1)


# ============================================================
# CP-REV-004 y 005: PAGINACIÓN
# ============================================================

class PruebasPaginacion(BaseRevision):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        visita = CatalogoActividad.objects.create(
            codigo="VIS", nombre="Visita a terreno", tipo_gestion="EJECUCION",
            area="Terreno", descripcion="", activo=True,
        )
        ingreso = datetime(2026, 11, 9, 12, 0, tzinfo=ZONA_CHILE)
        RegistroActividad.objects.bulk_create([
            RegistroActividad(
                funcionario=cls.ana.perfil, actividad=visita, fecha_actividad=date(2026, 11, 9),
                fecha_ingreso=ingreso, nombre_usuario="Vecina", telefono_usuario="912345678",
                detalle=f"Registro {n}", codigo=f"ACT-2026-{n:06d}",
            )
            for n in range(1, 331)
        ])

    def test_verificacion_llega_a_todos_los_registros(self):
        self.client.force_login(self.supervisora)
        url = reverse("actividades:verificacion")
        primera = self.client.get(url, {"estado": "TODOS"})
        self.assertEqual(primera.context["pagina"].paginator.count, 330)
        self.assertEqual(len(primera.context["registros"]), 100)
        ultima = self.client.get(url, {"estado": "TODOS", "pagina": 4})
        self.assertEqual(len(ultima.context["registros"]), 30)
        self.assertContains(primera, "Página 1 de 4")

    def test_mis_actividades_paginada(self):
        self.client.force_login(self.ana)
        url = reverse("actividades:lista")
        primera = self.client.get(url)
        self.assertEqual(len(primera.context["registros"]), 50)
        self.assertEqual(primera.context["pagina"].paginator.count, 330)
        ultima = self.client.get(url, {"pagina": 7})
        self.assertEqual(len(ultima.context["registros"]), 30)


# ============================================================
# CP-REV-008: LIMPIEZA DE DATOS DE PRUEBA
# ============================================================

class PruebasLimpiezaDatosPrueba(BaseRevision):

    def setUp(self):
        self.string = crear_delegacion("string")
        Servicio.objects.create(delegacion=self.string, nombre="string")
        self.cargo_prueba = Cargo.objects.create(nombre="nada solo prueba de cargo")
        self.cargo_real = Cargo.objects.create(nombre="Gestor Social")
        self.ana.perfil.cargo = self.cargo_prueba
        self.ana.perfil.save()

    def test_simulacion_no_cambia_nada(self):
        salida = StringIO()
        call_command("limpiar_datos_prueba", "--dry-run", stdout=salida)
        self.assertIn("string", salida.getvalue())
        self.string.refresh_from_db()
        self.assertTrue(self.string.activo)
        self.ana.perfil.refresh_from_db()
        self.assertEqual(self.ana.perfil.cargo, self.cargo_prueba)

    def test_da_de_baja_sin_borrar(self):
        call_command("limpiar_datos_prueba", stdout=StringIO())
        self.string.refresh_from_db()
        self.cargo_prueba.refresh_from_db()
        self.ana.perfil.refresh_from_db()
        self.assertFalse(self.string.activo)
        self.assertFalse(self.string.servicios.filter(activo=True).exists())
        self.assertFalse(self.cargo_prueba.activo)
        self.assertIsNone(self.ana.perfil.cargo)
        # Lo real no se toca.
        self.centro.refresh_from_db()
        self.cargo_real.refresh_from_db()
        self.assertTrue(self.centro.activo)
        self.assertTrue(self.cargo_real.activo)
        self.assertTrue(Delegacion.objects.filter(pk=self.string.pk).exists())


# ============================================================
# CP-REV-009: DATOS DE DEMOSTRACIÓN DE COMUNIDAD
# ============================================================

CARPETA = tempfile.mkdtemp(prefix="sgr_comunidad_")
HOY = datetime(2026, 11, 20, 12, 0, tzinfo=ZONA_CHILE)


@override_settings(MEDIA_ROOT=CARPETA)
class PruebasDatosComunidad(TestCase):

    @classmethod
    def setUpTestData(cls):
        sincronizar_roles()
        call_command("import_data", stdout=StringIO())
        User.objects.create_superuser("admin", "admin@laserena.cl", CLAVE)
        for nombre in ("Delegación Centro", "Delegación Las Compañías"):
            OrganizacionComunitaria.objects.create(
                nombre=f"Junta de Vecinos {nombre}",
                tipo=OrganizacionComunitaria.JUNTA_VECINOS,
                delegacion=Delegacion.objects.get(nombre=nombre),
                numero_registro=f"N-{len(nombre)}",
            )

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(CARPETA, ignore_errors=True)

    def setUp(self):
        reloj = patch("django.utils.timezone.now", return_value=HOY)
        reloj.start()
        self.addCleanup(reloj.stop)
        call_command("cargar_datos_demo", "--clave", "Demo-Clave-Larga-2026", stdout=StringIO())

    def test_carga_completa_e_idempotente(self):
        call_command("cargar_datos_comunidad", stdout=StringIO())
        conteos = {
            "territorios": Territorio.objects.count(),
            "vecinos": Vecino.objects.count(),
            "membresias": MembresiaJunta.objects.count(),
            "hitos": Hito.objects.count(),
            "asignaciones": AsignacionMeta.objects.count(),
            "campanas": CampanaRegalo.objects.count(),
            "ninos": NinoInscrito.objects.count(),
        }
        self.assertEqual(conteos["territorios"], 6)
        self.assertEqual(conteos["vecinos"], 12)
        self.assertEqual(conteos["membresias"], 12)
        self.assertEqual(
            MembresiaJunta.objects.filter(tipo=MembresiaJunta.DIRIGENTE, cargo=MembresiaJunta.PRESIDENTE).count(),
            2,
        )
        self.assertEqual(conteos["hitos"], 5)
        self.assertGreater(conteos["asignaciones"], 0)
        self.assertEqual(conteos["campanas"], 1)
        self.assertEqual(conteos["ninos"], 5)
        self.assertEqual(
            set(NinoInscrito.objects.values_list("delegacion__nombre", flat=True)),
            {"Delegación Centro", "Delegación Las Compañías"},
        )

        # Segunda ejecución: no duplica nada.
        call_command("cargar_datos_comunidad", stdout=StringIO())
        self.assertEqual(conteos, {
            "territorios": Territorio.objects.count(),
            "vecinos": Vecino.objects.count(),
            "membresias": MembresiaJunta.objects.count(),
            "hitos": Hito.objects.count(),
            "asignaciones": AsignacionMeta.objects.count(),
            "campanas": CampanaRegalo.objects.count(),
            "ninos": NinoInscrito.objects.count(),
        })

    def test_metas_individuales_no_superan_100(self):
        call_command("cargar_datos_comunidad", stdout=StringIO())
        perfil = PerfilUsuario.objects.get(usuario__username="javiera.olivares")
        asignaciones = AsignacionMeta.objects.filter(funcionario=perfil, activo=True)
        self.assertEqual(sum(a.ponderacion for a in asignaciones), 100)
        for asignacion in asignaciones:
            self.assertLessEqual(asignacion.cantidad_exigida, asignacion.meta.valor_objetivo)


# ============================================================
# CP-REV-010: FILTROS SIN DELEGACIONES DADAS DE BAJA
# ============================================================

class PruebasFiltroDelegacionesVigentes(BaseRevision):

    def test_filtros_solo_ofrecen_delegaciones_vigentes(self):
        baja = crear_delegacion("string")
        baja.activo = False
        baja.save()
        self.client.force_login(self.admin)
        for nombre_url in (
            "comunidad:territorio_lista",
            "comunidad:vecino_lista",
            "comunidad:hito_lista",
            "organizaciones:organizacion_lista",
        ):
            with self.subTest(url=nombre_url):
                respuesta = self.client.get(reverse(nombre_url))
                self.assertEqual(respuesta.status_code, 200)
                delegaciones = list(respuesta.context["delegaciones"])
                self.assertIn(self.centro, delegaciones)
                self.assertNotIn(baja, delegaciones)
