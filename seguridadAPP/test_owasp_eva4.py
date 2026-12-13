"""
Pruebas de seguridad OWASP Top 10 (2021) — Evaluación 4, Ingeniería de Software.

Pruebas de caja negra sobre la aplicación completa: se comportan como un
atacante o un usuario sin permisos y verifican confidencialidad, integridad
y disponibilidad de la información (Ley 21.459 de delitos informáticos:
acceso ilícito, ataque a la integridad de los datos).

CP-OWASP-001  A01  Ninguna página interna responde a un visitante sin sesión.
CP-OWASP-002  A01  La API exige token: sin él responde 401.
CP-OWASP-003  A01  El Administrativo recibe 403 en las páginas de administración.
CP-OWASP-004  A01  IDOR: un Administrativo no edita la actividad de otro.
CP-OWASP-005  A01  IDOR: un Administrativo no descarga la evidencia de otro.
CP-OWASP-006  A01  Un Supervisor no verifica registros de otra delegación.
CP-OWASP-007  A01  La API no entrega compromisos de otra delegación.
CP-OWASP-008  A02  Las contraseñas se guardan con hash, nunca en texto plano.
CP-OWASP-009  A03  Inyección SQL en los buscadores no rompe ni amplía resultados.
CP-OWASP-010  A03  XSS almacenado: el texto ingresado se muestra escapado.
CP-OWASP-011  A04  Diseño seguro: nadie verifica sus propios registros.
CP-OWASP-012  A05  Formularios sin token CSRF se rechazan (403).
CP-OWASP-013  A05  Cabeceras: X-Frame-Options DENY y nosniff.
CP-OWASP-014  A05  Un error 404 no expone trazas ni configuración.
CP-OWASP-015  A07  Bloqueo tras 5 intentos fallidos en la web (429).
CP-OWASP-016  A07  Bloqueo tras 5 intentos fallidos en la API (429).
CP-OWASP-017  A07  El mensaje de error no revela si el usuario existe.
CP-OWASP-018  A07  Sin «recordar sesión», la sesión expira al cerrar el navegador.
CP-OWASP-019  A07  Una contraseña débil se rechaza.
CP-OWASP-020  A08  Una evidencia con extensión peligrosa se rechaza.
CP-OWASP-021  A08  La evidencia se descarga como adjunto (no se ejecuta en el navegador).
CP-OWASP-022  A10  Redirección abierta: ?next= hacia otro dominio se ignora.
CP-OWASP-023  A07  Un usuario desactivado no puede usar su token de la API.
"""

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import URLPattern, URLResolver, get_resolver, reverse
from django.utils import timezone

from actividadesAPP.models import RegistroActividad
from tubo_gestionAPP.models import Compromiso

from .models import PerfilUsuario
from .roles import sincronizar_roles
from .test_revision_perfiles import CLAVE, crear_delegacion, crear_funcionario

User = get_user_model()

# Páginas que por diseño son públicas.
PUBLICAS = {
    "/",  # portada con el botón de ingreso
    "/seguridad/login/",
    "/seguridad/password-reset/completo/",
    "/seguridad/password-reset/",
    "/seguridad/password-reset/enviado/",
    "/seguridad/password-reset/completado/",
    "/api/token/",
    "/api/token/refresh/",
}


def rutas_sin_parametros(resolver=None, prefijo=""):
    """Todas las rutas del sistema que no necesitan un id en la URL."""
    resolver = resolver or get_resolver()
    for patron in resolver.url_patterns:
        ruta = prefijo + str(patron.pattern)
        if isinstance(patron, URLResolver):
            yield from rutas_sin_parametros(patron, ruta)
        elif isinstance(patron, URLPattern) and "<" not in ruta and "(" not in ruta:
            yield "/" + ruta.lstrip("^").rstrip("$")


class BaseOwasp(TestCase):

    @classmethod
    def setUpTestData(cls):
        sincronizar_roles()
        cls.centro = crear_delegacion("Centro")
        cls.antena = crear_delegacion("Antena")
        cls.supervisora = crear_funcionario("supervisora", "11111111-1", "Supervisor", cls.centro)
        cls.sup_antena = crear_funcionario("supantena", "22222222-2", "Supervisor", cls.antena)
        cls.ana = crear_funcionario("ana", "12345678-5", "Administrativo", cls.centro)
        cls.luis = crear_funcionario("luis", "44444444-4", "Administrativo", cls.antena)
        cls.admin = User.objects.create_superuser("admin", "admin@laserena.cl", CLAVE)

    def setUp(self):
        cache.clear()

    def registro_de(self, usuario, **extra):
        from sgr_maestrosAPP.models import CatalogoActividad
        actividad = CatalogoActividad.objects.filter(activo=True).first()
        if actividad is None:
            actividad = CatalogoActividad.objects.create(nombre="Visita a terreno", activo=True)
        datos = dict(
            funcionario=usuario.perfil, actividad=actividad, fecha_actividad=timezone.localdate(),
            solicitante_tipo="VECINO", nombre_usuario="María González",
            telefono_usuario="912345678", detalle="Visita", estado_tubo="EN_PROCESO",
        )
        datos.update(extra)
        return RegistroActividad.objects.create(**datos)


# ============================================================
# A01 — CONTROL DE ACCESO ROTO
# ============================================================

class A01ControlDeAcceso(BaseOwasp):

    def test_CP_OWASP_001_visitante_sin_sesion_no_ve_paginas_internas(self):
        """CP-OWASP-001: toda ruta interna redirige al login o niega el acceso."""
        anonimo = Client()
        expuestas = []
        revisadas = 0
        for ruta in sorted(set(rutas_sin_parametros())):
            # La documentación de la API se revisa aparte (informe, hallazgo H-SEG-03).
            if ruta in PUBLICAS or ruta.startswith(("/api/schema", "/api/swagger", "/api/redoc")):
                continue
            revisadas += 1
            respuesta = anonimo.get(ruta)
            ok = respuesta.status_code in (401, 403, 404, 405) or (
                respuesta.status_code == 302 and "/seguridad/login/" in respuesta["Location"]
            )
            if not ok:
                expuestas.append((ruta, respuesta.status_code))
        self.assertGreater(revisadas, 50)
        self.assertEqual(expuestas, [], f"Rutas accesibles sin sesión: {expuestas}")

    def test_CP_OWASP_002_api_sin_token_responde_401(self):
        """CP-OWASP-002."""
        for nombre in ("api_usuario_actual", "api_compromiso_lista", "api_delegacion_lista",
                       "api_meta_lista", "api_avance_lista"):
            respuesta = self.client.get(reverse(nombre))
            self.assertEqual(respuesta.status_code, 401, nombre)

    def test_CP_OWASP_003_administrativo_no_entra_a_administracion(self):
        """CP-OWASP-003: escalada vertical de privilegios."""
        self.client.force_login(self.ana)
        for nombre in ("seguridad:usuario_lista", "seguridad:usuario_crear", "seguridad:rol_lista",
                       "seguridad:cargo_lista", "seguridad:panel_administrador",
                       "actividades:verificacion"):
            respuesta = self.client.get(reverse(nombre))
            self.assertIn(respuesta.status_code, (302, 403), nombre)
            if respuesta.status_code == 302:
                self.assertNotIn(reverse(nombre), respuesta["Location"])

    def test_CP_OWASP_004_idor_editar_actividad_ajena(self):
        """CP-OWASP-004: cambiar el id en la URL no da acceso al registro de otro."""
        ajeno = self.registro_de(self.luis)
        self.client.force_login(self.ana)
        respuesta = self.client.get(reverse("actividades:editar", args=[ajeno.pk]))
        self.assertIn(respuesta.status_code, (403, 404))
        respuesta = self.client.post(reverse("actividades:editar", args=[ajeno.pk]), {"detalle": "alterado"})
        self.assertIn(respuesta.status_code, (403, 404))
        ajeno.refresh_from_db()
        self.assertEqual(ajeno.detalle, "Visita")

    def test_CP_OWASP_005_idor_evidencia_ajena(self):
        """CP-OWASP-005."""
        ajeno = self.registro_de(
            self.luis,
            evidencia=SimpleUploadedFile("acta.pdf", b"%PDF-1.4 prueba", content_type="application/pdf"),
        )
        self.client.force_login(self.ana)
        respuesta = self.client.get(reverse("actividades:evidencia", args=[ajeno.pk]))
        self.assertEqual(respuesta.status_code, 403)

    def test_CP_OWASP_006_supervisor_no_verifica_otra_delegacion(self):
        """CP-OWASP-006."""
        ajeno = self.registro_de(self.luis)
        self.client.force_login(self.supervisora)
        respuesta = self.client.post(reverse("actividades:verificar", args=[ajeno.pk]), {"estado": "APROBADA"})
        self.assertIn(respuesta.status_code, (403, 404))
        ajeno.refresh_from_db()
        self.assertEqual(ajeno.estado_verificacion, RegistroActividad.PENDIENTE)

    def test_CP_OWASP_007_api_no_entrega_compromisos_de_otra_delegacion(self):
        """CP-OWASP-007: la API aplica el mismo ámbito que la web."""
        ajeno = Compromiso.objects.create(tarea="Reparar luminaria Antena", cumplimiento=0,
                                          delegacion=self.antena, activo=True)
        self.client.force_login(self.ana)
        respuesta = self.client.get(reverse("api_compromiso_detalle", args=[ajeno.pk]))
        self.assertIn(respuesta.status_code, (403, 404))
        lista = self.client.get(reverse("api_compromiso_lista"))
        self.assertNotIn("Reparar luminaria Antena", lista.content.decode())


# ============================================================
# A02 — FALLAS CRIPTOGRÁFICAS
# ============================================================

class A02Criptografia(BaseOwasp):

    def test_CP_OWASP_008_contrasena_con_hash(self):
        """CP-OWASP-008: en la base solo queda el hash, no la contraseña."""
        self.ana.refresh_from_db()
        self.assertNotIn(CLAVE, self.ana.password)
        self.assertRegex(self.ana.password, r"^[a-z0-9_]+\$")
        from django.conf import global_settings
        import config.settings_pruebas as pruebas  # noqa: F401
        # Producción usa los hashers por defecto de Django (PBKDF2 primero).
        self.assertTrue(global_settings.PASSWORD_HASHERS[0].endswith("PBKDF2PasswordHasher"))


# ============================================================
# A03 — INYECCIÓN
# ============================================================

class A03Inyeccion(BaseOwasp):

    CARGAS = ["' OR '1'='1", "1; DROP TABLE auth_user;--", "\" OR 1=1 --", "%' UNION SELECT password FROM auth_user --"]

    def test_CP_OWASP_009_inyeccion_sql_en_buscadores(self):
        """CP-OWASP-009: el ORM parametriza; la carga se busca como texto."""
        self.registro_de(self.ana)
        self.client.force_login(self.admin)
        for ruta in ("/actividades/verificacion/", "/seguridad/usuarios/", "/gestion/compromisos/",
                     "/organizaciones/", "/oficina-partes/"):
            for carga in self.CARGAS:
                respuesta = self.client.get(ruta, {"q": carga, "buscar": carga})
                self.assertEqual(respuesta.status_code, 200, f"{ruta} {carga}")
                self.assertNotIn("pbkdf2_sha256$", respuesta.content.decode())
        self.assertTrue(User.objects.filter(username="admin").exists())

    def test_CP_OWASP_010_xss_almacenado_se_escapa(self):
        """CP-OWASP-010: un <script> guardado se muestra como texto."""
        carga = "<script>alert('xss')</script>"
        self.registro_de(self.ana, detalle=carga, nombre_usuario=carga)
        self.client.force_login(self.ana)
        html = self.client.get(reverse("actividades:lista")).content.decode()
        self.assertNotIn(carga, html)
        self.assertIn("&lt;script&gt;", html)


# ============================================================
# A04 — DISEÑO INSEGURO
# ============================================================

class A04Diseno(BaseOwasp):

    def test_CP_OWASP_011_nadie_verifica_lo_suyo(self):
        """CP-OWASP-011: separación de funciones."""
        propio = self.registro_de(self.supervisora)
        self.client.force_login(self.supervisora)
        respuesta = self.client.post(reverse("actividades:verificar", args=[propio.pk]), {"estado": "APROBADA"})
        self.assertIn(respuesta.status_code, (403, 404))
        propio.refresh_from_db()
        self.assertEqual(propio.estado_verificacion, RegistroActividad.PENDIENTE)


# ============================================================
# A05 — CONFIGURACIÓN DE SEGURIDAD INCORRECTA
# ============================================================

class A05Configuracion(BaseOwasp):

    def test_CP_OWASP_012_csrf_obligatorio(self):
        """CP-OWASP-012: un POST sin token CSRF se rechaza."""
        estricto = Client(enforce_csrf_checks=True)
        respuesta = estricto.post(reverse("seguridad:login"), {"username": "ana", "password": CLAVE})
        self.assertEqual(respuesta.status_code, 403)
        estricto.force_login(self.ana)
        respuesta = estricto.post(reverse("actividades:crear"), {"detalle": "x"})
        self.assertEqual(respuesta.status_code, 403)
        self.assertFalse(RegistroActividad.objects.exists())

    def test_CP_OWASP_013_cabeceras_de_seguridad(self):
        """CP-OWASP-013: anti-clickjacking y sin adivinar el tipo de archivo."""
        respuesta = self.client.get(reverse("seguridad:login"))
        self.assertEqual(respuesta["X-Frame-Options"], "DENY")
        self.assertEqual(respuesta["X-Content-Type-Options"], "nosniff")
        self.assertIn("Referrer-Policy", respuesta)

    @override_settings(DEBUG=False)
    def test_CP_OWASP_014_error_404_sin_detalles_internos(self):
        """CP-OWASP-014."""
        respuesta = self.client.get("/ruta-que-no-existe-xyz/")
        self.assertEqual(respuesta.status_code, 404)
        html = respuesta.content.decode()
        for fuga in ("Traceback", "urlpatterns", "SECRET_KEY", "DATABASES", "Django tried"):
            self.assertNotIn(fuga, html)


# ============================================================
# A07 — FALLAS DE IDENTIFICACIÓN Y AUTENTICACIÓN
# ============================================================

class A07Autenticacion(BaseOwasp):

    def test_CP_OWASP_015_bloqueo_web_tras_5_intentos(self):
        """CP-OWASP-015: fuerza bruta en el formulario web."""
        for _ in range(5):
            self.client.post(reverse("seguridad:login"), {"username": "12.345.678-5", "password": "mala"})
        respuesta = self.client.post(reverse("seguridad:login"), {"username": "12345678-5", "password": CLAVE})
        self.assertEqual(respuesta.status_code, 429)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_CP_OWASP_016_bloqueo_api_tras_5_intentos(self):
        """CP-OWASP-016: la API comparte el bloqueo de la web."""
        url = reverse("api_token")
        for _ in range(5):
            self.client.post(url, {"username": "12345678-5", "password": "mala"}, content_type="application/json")
        respuesta = self.client.post(url, {"username": "12345678-5", "password": CLAVE}, content_type="application/json")
        self.assertEqual(respuesta.status_code, 429)
        self.assertNotIn("access", respuesta.json())

    def test_CP_OWASP_017_mensaje_generico(self):
        """CP-OWASP-017: misma respuesta para usuario inexistente y clave mala."""
        existe = self.client.post(reverse("seguridad:login"), {"username": "12345678-5", "password": "mala"})
        cache.clear()
        no_existe = self.client.post(reverse("seguridad:login"), {"username": "99999999-9", "password": "mala"})
        self.assertEqual(existe.status_code, no_existe.status_code)
        errores_a = existe.context["form"].non_field_errors()
        errores_b = no_existe.context["form"].non_field_errors()
        self.assertEqual(list(errores_a), list(errores_b))

    def test_CP_OWASP_018_sesion_expira_al_cerrar_navegador(self):
        """CP-OWASP-018."""
        self.client.post(reverse("seguridad:login"), {"username": "12345678-5", "password": CLAVE})
        self.assertIn("_auth_user_id", self.client.session)
        self.assertTrue(self.client.session.get_expire_at_browser_close())

    def test_CP_OWASP_019_contrasena_debil_rechazada(self):
        """CP-OWASP-019: validadores de contraseña de producción."""
        for debil in ("123456", "password", "ana", "11111111"):
            with self.assertRaises(ValidationError, msg=debil):
                validate_password(debil, user=self.ana)

    def test_CP_OWASP_023_usuario_desactivado_no_usa_token(self):
        """CP-OWASP-023: CHECK_USER_IS_ACTIVE."""
        token = self.client.post(reverse("api_token"), {"username": "12345678-5", "password": CLAVE},
                                 content_type="application/json").json()["access"]
        User.objects.filter(pk=self.ana.pk).update(is_active=False)
        respuesta = self.client.get(reverse("api_usuario_actual"), HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(respuesta.status_code, 401)


# ============================================================
# A08 — INTEGRIDAD DE SOFTWARE Y DATOS (ARCHIVOS)
# ============================================================

class A08Archivos(BaseOwasp):

    def test_CP_OWASP_020_evidencia_con_extension_peligrosa(self):
        """CP-OWASP-020: solo PDF, JPG y PNG."""
        from actividadesAPP.models import validar_evidencia
        for nombre in ("virus.exe", "pagina.html", "script.js", "imagen.svg", "acta.pdf.php"):
            with self.assertRaises(ValidationError, msg=nombre):
                validar_evidencia(SimpleUploadedFile(nombre, b"contenido"))

    def test_CP_OWASP_021_evidencia_se_descarga_como_adjunto(self):
        """CP-OWASP-021: Content-Disposition attachment + nosniff."""
        propio = self.registro_de(
            self.ana,
            evidencia=SimpleUploadedFile("foto.png", b"<html><script>alert(1)</script>", content_type="image/png"),
        )
        self.client.force_login(self.ana)
        respuesta = self.client.get(reverse("actividades:evidencia", args=[propio.pk]))
        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(respuesta["Content-Disposition"].startswith("attachment"))
        self.assertEqual(respuesta["X-Content-Type-Options"], "nosniff")


# ============================================================
# A10 / REDIRECCIONES
# ============================================================

class A10Redirecciones(BaseOwasp):

    def test_CP_OWASP_022_redireccion_abierta(self):
        """CP-OWASP-022: ?next= hacia otro dominio no se sigue."""
        url = reverse("seguridad:login") + "?next=https://sitio-malicioso.example/robar"
        respuesta = self.client.post(url, {"username": "12345678-5", "password": CLAVE,
                                           "next": "https://sitio-malicioso.example/robar"})
        self.assertEqual(respuesta.status_code, 302)
        self.assertNotIn("sitio-malicioso", respuesta["Location"])


# ============================================================
# DEFECTOS DEL RECORRIDO EXPLORATORIO (EVA 4): BOTONES QUE LLEVABAN A 403
# ============================================================

class DefectosRecorridoEva4(BaseOwasp):
    """
    CP-E4-001  El Supervisor no ve «Nuevo servicio» ni «Editar» en otra delegación (DEF-E4-01).
    CP-E4-002  El Administrativo no ve «Corregir» en niños inscritos por otro (DEF-E4-02).
    CP-E4-003  Un Administrador sin ficha no ve «Mis actividades» ni «Mi matriz» (DEF-E4-03).
    """

    def test_CP_E4_001_servicios_de_otra_delegacion_sin_botones(self):
        from delegacionesAPP.models import Servicio
        Servicio.objects.create(delegacion=self.antena, nombre="Biblioteca", activo=True)
        Servicio.objects.create(delegacion=self.centro, nombre="Consultorio", activo=True)
        self.client.force_login(self.supervisora)
        ajena = self.client.get(reverse("delegacion_detalle", args=[self.antena.pk])).content.decode()
        self.assertNotIn(reverse("servicio_crear", args=[self.antena.pk]), ajena)
        self.assertNotIn("/editar/", ajena.split("Servicios de la delegación")[-1])
        propia = self.client.get(reverse("delegacion_detalle", args=[self.centro.pk])).content.decode()
        self.assertIn(reverse("servicio_crear", args=[self.centro.pk]), propia)

    def test_CP_E4_002_ninos_de_otro_sin_boton_corregir(self):
        from datetime import date, timedelta
        from beneficiosAPP.models import CampanaRegalo, NinoInscrito
        from beneficiosAPP.tests import rut_con_dv
        hoy = timezone.localdate()
        campana = CampanaRegalo.objects.create(
            tipo=CampanaRegalo.NAVIDAD, anio=hoy.year, edad_maxima=12,
            fecha_inicio=hoy - timedelta(days=10), fecha_fin=hoy + timedelta(days=20),
        )
        def inscribir(usuario, numero):
            nino = NinoInscrito(
                campana=campana, rut=rut_con_dv(numero), nombre="Sofía", apellido="Rojas",
                sexo=NinoInscrito.FEMENINO, fecha_nacimiento=date(2018, 5, 10),
                delegacion=usuario.perfil.delegacion, registrado_por=usuario,
            )
            nino.full_clean()
            nino.save()
            return nino
        de_ana = inscribir(self.ana, 25123456)
        de_supervisora = inscribir(self.supervisora, 25123457)

        self.client.force_login(self.ana)
        html = self.client.get(reverse("beneficios:nino_lista")).content.decode()
        self.assertIn(reverse("beneficios:nino_editar", args=[de_ana.pk]), html)
        self.assertNotIn(reverse("beneficios:nino_editar", args=[de_supervisora.pk]), html)
        self.assertEqual(
            self.client.get(reverse("beneficios:nino_editar", args=[de_supervisora.pk])).status_code, 403
        )

        # La Supervisora de la delegación sí corrige ambos.
        self.client.force_login(self.supervisora)
        html = self.client.get(reverse("beneficios:nino_lista")).content.decode()
        self.assertIn(reverse("beneficios:nino_editar", args=[de_ana.pk]), html)
        self.assertIn(reverse("beneficios:nino_editar", args=[de_supervisora.pk]), html)

    def test_CP_E4_003_admin_sin_ficha_no_ve_mis_actividades(self):
        self.client.force_login(self.admin)
        html = self.client.get(reverse("seguridad:panel_administrador")).content.decode()
        self.assertNotIn(f'href="{reverse("actividades:lista")}"', html)
        self.assertNotIn(f'href="{reverse("actividades:matriz")}"', html)
        for pagina in ("actividades:tubo", "actividades:crear", "inicio"):
            html = self.client.get(reverse(pagina)).content.decode()
            self.assertNotIn(f'href="{reverse("actividades:lista")}"', html, pagina)
        self.client.force_login(self.ana)
        html = self.client.get(reverse("seguridad:panel_administrativo")).content.decode()
        self.assertIn(f'href="{reverse("actividades:matriz")}"', html)
