"""
Revisión de seguridad de la API REST, Evaluación 4 (Camilo Villalobos).

Las pruebas CP-API-001 a 039, CP-SEG-001 a 009, CP-ASG y CP-AVA revisan cada
recurso por separado. Estas pruebas revisan la API completa de una vez: las
rutas se leen del enrutador de Django, así que una ruta nueva queda cubierta
sin agregarla a mano.

CP-API-SEG-001  Ninguna ruta protegida responde sin token (401).
CP-API-SEG-002  Ninguna ruta protegida acepta un token mal formado (401).
CP-API-SEG-003  Un JWT sin firma (algoritmo "none") se rechaza.
CP-API-SEG-004  Un JWT firmado con otra clave se rechaza aunque diga ser
                el Administrador.
CP-API-SEG-005  El token de refresco no sirve como token de acceso.
CP-API-SEG-006  El token de acceso no sirve para renovar tokens.
CP-API-SEG-007  Las respuestas que entregan tokens no se guardan en caché.
CP-API-SEG-008  El inicio de sesión no revela si un usuario existe.
CP-API-SEG-009  /api/yo/ entrega solo los datos del perfil, sin claves.
CP-API-SEG-010  Ningún listado entrega claves, hashes ni tokens.
CP-API-SEG-011  El Funcionario no crea ni da de baja registros de los
                mantenedores (403 en cada ruta).
CP-API-SEG-012  El Coordinador no modifica los mantenedores comunes a todas
                las delegaciones (403 en cada ruta).
CP-API-SEG-013  Al crear un compromiso no se pueden fijar delegación,
                cumplimiento, semáforo ni autor (asignación masiva).
CP-API-SEG-014  Un Funcionario no crea reportes en otra delegación (sí en
                la suya).
CP-API-SEG-015  Un sitio externo no recibe permiso CORS para leer la API.
"""
import re
from datetime import timedelta

import jwt
from django.conf import settings
from django.urls import get_resolver
from rest_framework_simplejwt.tokens import RefreshToken

from .tests import BaseAPI, crear_delegacion
from tubo_gestionAPP.tests import CLAVE

# Rutas que no exigen token por diseño: el inicio de sesión, la renovación
# y la documentación OpenAPI (ver la observación en el informe de pruebas).
RUTAS_PUBLICAS = (
    "api/token/",
    "api/token/refresh/",
    "api/schema/",
    "api/swagger/",
    "api/redoc/",
)
METODOS = ("get", "post", "put", "patch", "delete")
TEXTOS_PROHIBIDOS = ("password", "pbkdf2", "argon2", "\"access\"",
                     "\"refresh\"", "secret", "is_superuser")


def rutas_de_la_api():
    """Todas las rutas bajo /api/, leídas del enrutador de Django."""
    rutas = []

    def recorrer(patrones, prefijo=""):
        for patron in patrones:
            texto = prefijo + str(patron.pattern)
            if hasattr(patron, "url_patterns"):
                recorrer(patron.url_patterns, texto)
            elif texto.startswith("api/"):
                rutas.append(texto)

    recorrer(get_resolver().url_patterns)
    return rutas


def como_url(ruta, pk=1):
    return "/" + re.sub(r"<int:\w+>", str(pk), ruta)


class BaseSeguridadAPI(BaseAPI):

    def setUp(self):
        self.rutas_protegidas = [
            r for r in rutas_de_la_api() if r not in RUTAS_PUBLICAS
        ]

    def pedir_tokens(self, username="22.222.222-2", password=CLAVE):
        return self.client.post(
            "/api/token/",
            {"username": username, "password": password},
            format="json",
        )

    def usar_token(self, token):
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")


# ============================================================
# TOKENS
# ============================================================

class PruebasTokensEva4(BaseSeguridadAPI):

    def test_cp_api_seg_001_ninguna_ruta_responde_sin_token(self):
        """CP-API-SEG-001: todas las rutas protegidas responden 401 sin token."""
        # Si el enrutador dejara de entregar rutas, la prueba no diría nada.
        self.assertGreaterEqual(len(self.rutas_protegidas), 40)
        for ruta in self.rutas_protegidas:
            for metodo in METODOS:
                with self.subTest(ruta=ruta, metodo=metodo):
                    respuesta = getattr(self.client, metodo)(
                        como_url(ruta), {}, format="json"
                    )
                    self.assertEqual(respuesta.status_code, 401)

    def test_cp_api_seg_002_token_mal_formado_responde_401(self):
        """CP-API-SEG-002: un token que no es JWT no abre ninguna ruta."""
        self.usar_token("esto-no-es-un-token")
        for ruta in self.rutas_protegidas:
            with self.subTest(ruta=ruta):
                respuesta = self.client.get(como_url(ruta))
                self.assertEqual(respuesta.status_code, 401)

    def test_cp_api_seg_003_jwt_sin_firma_se_rechaza(self):
        """CP-API-SEG-003: un JWT con algoritmo "none" se rechaza."""
        acceso = RefreshToken.for_user(self.admin).access_token
        sin_firma = jwt.encode(dict(acceso.payload), key=None, algorithm="none")
        self.usar_token(sin_firma)
        self.assertEqual(self.client.get("/api/yo/").status_code, 401)

    def test_cp_api_seg_004_jwt_firmado_con_otra_clave_se_rechaza(self):
        """CP-API-SEG-004: un JWT de Administrador con firma falsa se rechaza."""
        acceso = RefreshToken.for_user(self.admin).access_token
        falso = jwt.encode(
            dict(acceso.payload),
            key="una-clave-que-el-servidor-no-conoce-" + "x" * 32,
            algorithm="HS256",
        )
        self.usar_token(falso)
        self.assertEqual(self.client.get("/api/delegaciones/").status_code, 401)

    def test_cp_api_seg_005_refresh_no_sirve_como_acceso(self):
        """CP-API-SEG-005: el token de refresco no abre las rutas protegidas."""
        tokens = self.pedir_tokens().data
        self.usar_token(tokens["refresh"])
        self.assertEqual(self.client.get("/api/yo/").status_code, 401)
        self.assertEqual(self.client.get("/api/compromisos/").status_code, 401)

    def test_cp_api_seg_006_acceso_no_sirve_para_renovar(self):
        """CP-API-SEG-006: /api/token/refresh/ no acepta un token de acceso."""
        tokens = self.pedir_tokens().data
        respuesta = self.client.post(
            "/api/token/refresh/", {"refresh": tokens["access"]}, format="json"
        )
        self.assertEqual(respuesta.status_code, 401)
        self.assertNotIn("access", respuesta.data)

    def test_cp_api_seg_007_respuestas_con_tokens_no_se_guardan_en_cache(self):
        """CP-API-SEG-007: /token/ y /token/refresh/ responden Cache-Control: no-store."""
        respuesta = self.pedir_tokens()
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("no-store", respuesta.get("Cache-Control", ""))
        self.assertEqual(respuesta.get("Pragma"), "no-cache")

        renovacion = self.client.post(
            "/api/token/refresh/",
            {"refresh": respuesta.data["refresh"]},
            format="json",
        )
        self.assertEqual(renovacion.status_code, 200)
        self.assertIn("no-store", renovacion.get("Cache-Control", ""))

    def test_cp_api_seg_008_login_no_revela_si_el_usuario_existe(self):
        """CP-API-SEG-008: mismo código y mensaje para usuario inexistente y clave errónea."""
        inexistente = self.pedir_tokens("99.999.999-9", "clave-cualquiera")
        clave_mala = self.pedir_tokens("12.345.678-5", "clave-cualquiera")
        self.assertEqual(inexistente.status_code, 401)
        self.assertEqual(clave_mala.status_code, 401)
        self.assertEqual(inexistente.data, clave_mala.data)


# ============================================================
# DATOS QUE NO DEBEN SALIR
# ============================================================

class PruebasFiltracionEva4(BaseSeguridadAPI):

    def test_cp_api_seg_009_yo_entrega_solo_datos_del_perfil(self):
        """CP-API-SEG-009: /api/yo/ no entrega claves, permisos ni tokens."""
        self.usar_token(self.pedir_tokens().data["access"])
        datos = self.client.get("/api/yo/").json()
        self.assertEqual(
            set(datos),
            {"id", "username", "nombre", "email", "rut", "perfil",
             "delegacion", "cargo"},
        )

    def test_cp_api_seg_010_ningun_listado_entrega_claves_ni_tokens(self):
        """CP-API-SEG-010: los listados, vistos por el Administrador, no tienen secretos."""
        self.como(self.admin)
        self.client.post(
            "/api/compromisos/", {"tarea": "Revisar luminaria"}, format="json"
        )
        listados = [
            r for r in self.rutas_protegidas
            if "<int:" not in r and r not in ("api/sesion-web/",)
        ]
        for ruta in listados:
            with self.subTest(ruta=ruta):
                respuesta = self.client.get(como_url(ruta))
                self.assertEqual(respuesta.status_code, 200)
                contenido = respuesta.content.decode().lower()
                for texto in TEXTOS_PROHIBIDOS:
                    self.assertNotIn(texto, contenido)


# ============================================================
# PERMISOS POR PERFIL EN CADA RUTA
# ============================================================

class PruebasPermisosPorRutaEva4(BaseSeguridadAPI):

    # Rutas de los mantenedores donde el Funcionario no crea ni da de baja.
    ESCRITURA_PROHIBIDA_FUNCIONARIO = (
        ("post", "api/delegaciones/"),
        ("post", "api/delegaciones/<int:pk>/desactivar/"),
        ("post", "api/delegaciones/<int:pk>/reactivar/"),
        ("post", "api/servicios/"),
        ("post", "api/servicios/<int:pk>/desactivar/"),
        ("post", "api/servicios/<int:pk>/reactivar/"),
        ("post", "api/compromisos/<int:pk>/desactivar/"),
        ("post", "api/compromisos/<int:pk>/reactivar/"),
        ("post", "api/catalogo/"),
        ("post", "api/catalogo/<int:pk>/desactivar/"),
        ("post", "api/catalogo/<int:pk>/reactivar/"),
        ("post", "api/periodos/"),
        ("post", "api/metas/"),
        ("post", "api/metas/<int:pk>/desactivar/"),
        ("post", "api/metas/<int:pk>/reactivar/"),
        ("post", "api/asignaciones/"),
        ("post", "api/zonas-riesgo/"),
        ("post", "api/zonas-riesgo/<int:pk>/reactivar/"),
        ("post", "api/contactos-emergencia/"),
        ("post", "api/contactos-emergencia/<int:pk>/reactivar/"),
        ("post", "api/reportes/<int:pk>/reactivar/"),
        ("post", "api/reportes/<int:pk>/resolver/"),
        ("post", "api/derivaciones/"),
    )

    # Mantenedores comunes a todas las delegaciones: solo el Administrador.
    ESCRITURA_PROHIBIDA_COORDINADOR = (
        ("post", "api/delegaciones/"),
        ("post", "api/delegaciones/<int:pk>/desactivar/"),
        ("post", "api/delegaciones/<int:pk>/reactivar/"),
        ("post", "api/catalogo/"),
        ("post", "api/catalogo/<int:pk>/desactivar/"),
        ("post", "api/catalogo/<int:pk>/reactivar/"),
        ("post", "api/periodos/"),
        ("post", "api/metas/"),
        ("post", "api/metas/<int:pk>/desactivar/"),
        ("post", "api/metas/<int:pk>/reactivar/"),
        ("post", "api/avances/"),
    )

    def revisar(self, usuario, prohibidas):
        rutas = set(rutas_de_la_api())
        self.como(usuario)
        for metodo, ruta in prohibidas:
            with self.subTest(ruta=ruta, metodo=metodo):
                # Si la ruta cambia de nombre, la prueba avisa en vez de
                # quedar revisando una ruta que ya no existe.
                self.assertIn(ruta, rutas)
                respuesta = getattr(self.client, metodo)(
                    como_url(ruta, self.centro.pk), {}, format="json"
                )
                self.assertEqual(respuesta.status_code, 403)

    def test_cp_api_seg_011_funcionario_no_escribe_en_mantenedores(self):
        """CP-API-SEG-011: el Funcionario recibe 403 en 23 rutas de escritura."""
        self.revisar(self.administrativo_centro, self.ESCRITURA_PROHIBIDA_FUNCIONARIO)

    def test_cp_api_seg_012_coordinador_no_escribe_en_mantenedores_comunes(self):
        """CP-API-SEG-012: el Coordinador recibe 403 en 11 rutas de escritura."""
        self.revisar(self.supervisor, self.ESCRITURA_PROHIBIDA_COORDINADOR)

    def test_cp_api_seg_013_compromiso_nuevo_ignora_campos_protegidos(self):
        """CP-API-SEG-013: delegación, cumplimiento, semáforo y autor no se fijan al crear."""
        self.como(self.administrativo_centro)
        respuesta = self.client.post(
            "/api/compromisos/",
            {
                "tarea": "Reparar luminaria de pasaje",
                "delegacion": self.rural.pk,
                "cumplimiento": 100,
                "estado": "verde",
                "creado_por": self.admin.pk,
            },
            format="json",
        )
        self.assertEqual(respuesta.status_code, 201)
        self.assertIsNone(respuesta.data["delegacion"])
        self.assertEqual(respuesta.data["cumplimiento"], 0)
        self.assertEqual(respuesta.data["estado"], "rojo")

        from tubo_gestionAPP.models import Compromiso
        compromiso = Compromiso.objects.get(pk=respuesta.data["id"])
        self.assertEqual(compromiso.creado_por, self.administrativo_centro)

    def test_cp_api_seg_014_funcionario_no_crea_reportes_en_otra_delegacion(self):
        """CP-API-SEG-014: un reporte en otra delegación se rechaza y no se guarda."""
        from reportesCiudadanosAPP.models import ReporteCiudadano

        def reportar(delegacion):
            return self.client.post(
                "/api/reportes/",
                {
                    "delegacion": delegacion.pk,
                    "tipo": "alumbrado",
                    "descripcion": "Luminaria apagada",
                    "ubicacion": "Pasaje de prueba 123",
                },
                format="json",
            )

        self.como(self.administrativo_centro)
        # La delegación ajena ni siquiera es una opción válida del formulario
        # (400); si llegara a serlo, verificar_ambito respondería 403.
        ajena = reportar(self.rural)
        self.assertIn(ajena.status_code, (400, 403))
        self.assertFalse(ReporteCiudadano.objects.filter(delegacion=self.rural).exists())

        # Control: en su propia delegación sí puede reportar.
        propia = reportar(self.centro)
        self.assertEqual(propia.status_code, 201)

    def test_cp_api_seg_015_sitio_externo_no_recibe_permiso_cors(self):
        """CP-API-SEG-015: sin cabecera Access-Control-Allow-Origin para otros sitios."""
        self.como(self.admin)
        respuesta = self.client.get(
            "/api/delegaciones/", HTTP_ORIGIN="https://sitio-externo.example"
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotIn("Access-Control-Allow-Origin", respuesta)
