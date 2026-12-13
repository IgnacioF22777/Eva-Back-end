"""
Nombres visibles de los perfiles (Evaluación 4).

En pantalla se usan los nombres de la guía del cliente: Administrador,
Coordinador y Funcionario. Los grupos de la base y la API conservan sus
identificadores (Supervisor y Administrativo).

CP-PRF-001  Cada perfil ve su nombre nuevo en el menú y en su panel.
CP-PRF-002  Listado, filtro y formulario de usuarios usan los nombres nuevos.
CP-PRF-003  La API conserva los identificadores que usa SGR Móvil.
CP-PRF-004  Un perfil base no se renombra al editar sus permisos.
CP-PRF-005  No se crea un rol con el nombre visible de un perfil base.
CP-PRF-006  Los roles se buscan por el nombre que se ve en pantalla.
CP-PRF-007  El Coordinador conserva «Puntaje del Equipo»; el Funcionario no.
"""
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from delegacionesAPP.models import Delegacion

from .forms import RolForm, UsuarioForm
from .models import PerfilUsuario
from .perfiles import ADMINISTRADOR, ADMINISTRATIVO, SUPERVISOR
from .roles import sincronizar_roles

User = get_user_model()


class PruebasNombresPerfiles(TestCase):

    @classmethod
    def setUpTestData(cls):
        sincronizar_roles()
        cls.delegacion = Delegacion.objects.create(
            nombre="Delegación Centro", encargado="Ana Pérez",
            email="centro@laserena.cl",
        )
        cls.usuarios = {}
        for perfil, rut in (
            (ADMINISTRADOR, "111111111"),
            (SUPERVISOR, "222222222"),
            (ADMINISTRATIVO, "333333333"),
        ):
            usuario = User.objects.create_user(rut, f"{rut}@laserena.cl", "Clave-Prueba-2026")
            usuario.groups.add(Group.objects.get(name=perfil))
            PerfilUsuario.objects.update_or_create(
                usuario=usuario,
                defaults={
                    "rut": rut,
                    "delegacion": None if perfil == ADMINISTRADOR else cls.delegacion,
                    "debe_cambiar_password": False,
                },
            )
            cls.usuarios[perfil] = User.objects.get(pk=usuario.pk)

    def entrar(self, perfil):
        self.client.force_login(self.usuarios[perfil])

    def test_cp_prf_001_cada_perfil_ve_su_nombre_nuevo(self):
        for perfil, nombre, anterior in (
            (SUPERVISOR, "Coordinador", "Supervisor"),
            (ADMINISTRATIVO, "Funcionario", "Administrativo"),
        ):
            with self.subTest(perfil=perfil):
                self.entrar(perfil)
                respuesta = self.client.get(reverse("seguridad:panel"), follow=True)
                self.assertContains(respuesta, f"Perfil: {nombre}")
                self.assertContains(respuesta, f"Panel de {nombre}")
                self.assertNotContains(respuesta, anterior)

    def test_cp_prf_002_usuarios_con_los_nombres_nuevos(self):
        self.entrar(ADMINISTRADOR)
        for ruta in ("usuario_lista", "usuario_crear", "rol_lista", "panel_administrador"):
            with self.subTest(ruta=ruta):
                respuesta = self.client.get(reverse(f"seguridad:{ruta}"))
                self.assertContains(respuesta, "Coordinador")
                self.assertContains(respuesta, "Funcionario")
                self.assertNotContains(respuesta, "Supervisor")
                self.assertNotContains(respuesta, "Administrativo")

    def test_cp_prf_002_mensajes_del_formulario_de_usuario(self):
        grupo = Group.objects.get(name=SUPERVISOR)
        formulario = UsuarioForm({"groups": [grupo.pk]}, editor=self.usuarios[ADMINISTRADOR])
        self.assertIn("El perfil Coordinador debe tener", str(formulario.errors["delegacion"]))

        otro = Group.objects.create(name="Auditor externo")
        formulario = UsuarioForm({"groups": [otro.pk]}, editor=self.usuarios[ADMINISTRADOR])
        self.assertIn(
            "Administrador, Coordinador, Funcionario",
            str(formulario.errors["groups"]),
        )

    def test_cp_prf_003_la_api_conserva_los_identificadores(self):
        for perfil in (ADMINISTRADOR, SUPERVISOR, ADMINISTRATIVO):
            with self.subTest(perfil=perfil):
                cliente = APIClient()
                cliente.force_authenticate(self.usuarios[perfil])
                self.assertEqual(cliente.get("/api/yo/").json()["perfil"], perfil)

    def test_cp_prf_004_un_perfil_base_no_se_renombra(self):
        self.entrar(ADMINISTRADOR)
        grupo = Group.objects.get(name=SUPERVISOR)
        ruta = reverse("seguridad:rol_editar", args=[grupo.pk])
        self.assertContains(self.client.get(ruta), 'value="Coordinador"')

        permisos = list(grupo.permissions.values_list("pk", flat=True))
        respuesta = self.client.post(ruta, {"name": "Otro nombre", "permissions": permisos})
        self.assertRedirects(respuesta, reverse("seguridad:rol_lista"))
        grupo.refresh_from_db()
        self.assertEqual(grupo.name, SUPERVISOR)
        self.assertEqual(grupo.permissions.count(), len(permisos))

    def test_cp_prf_005_no_se_duplica_el_nombre_visible(self):
        for nombre in ("Coordinador", "funcionario", "Supervisor"):
            with self.subTest(nombre=nombre):
                self.assertIn("name", RolForm({"name": nombre}).errors)
        self.assertNotIn("name", RolForm({"name": "Auditor externo"}).errors)

    def test_cp_prf_006_busqueda_de_roles_por_nombre_visible(self):
        self.entrar(ADMINISTRADOR)
        respuesta = self.client.get(reverse("seguridad:rol_lista"), {"q": "coordin"})
        self.assertContains(respuesta, "<strong>Coordinador</strong>")
        self.assertNotContains(respuesta, "<strong>Funcionario</strong>")

    def test_cp_prf_007_el_menu_sigue_el_perfil_y_no_la_etiqueta(self):
        enlace = f'href="{reverse("puntaje_equipo:equipo")}"'
        for perfil, visible in ((ADMINISTRADOR, True), (SUPERVISOR, True), (ADMINISTRATIVO, False)):
            with self.subTest(perfil=perfil):
                self.entrar(perfil)
                respuesta = self.client.get(reverse("inicio"))
                (self.assertContains if visible else self.assertNotContains)(respuesta, enlace)
