"""
Base de las pruebas de navegador del SGR.

Cada clase de pruebas levanta el SGR en un servidor temporal
(``StaticLiveServerTestCase``, con la base SQLite en memoria de
``config.settings_pruebas``) y abre un navegador real que lo recorre.

Variables de entorno (todas opcionales):

``SGR_NAVEGADOR``
    ``chrome``, ``edge`` o ``firefox``. Sin ella se usa el primero que
    funcione, en ese orden.
``SGR_NAVEGADOR_VISIBLE=1``
    Muestra la ventana del navegador, por ejemplo para una demostración.
``SGR_SELENIUM_OBLIGATORIO=1``
    Si falta Selenium o el navegador, las pruebas fallan en vez de
    omitirse. GitHub Actions la usa para no quedar en verde sin probar.
``SGR_CAPTURAS=<carpeta>``
    Cuando una prueba falla, guarda ahí una captura y el HTML de la página.
"""

import os
import unittest
from pathlib import Path
from urllib.parse import urlparse

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.cache import cache
from django.test import tag

from .datos import CLAVE

try:
    from selenium import webdriver
    from selenium.common.exceptions import TimeoutException
    from selenium.webdriver.common.by import By
    from selenium.webdriver.common.keys import Keys
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.support.ui import Select, WebDriverWait
except ImportError:  # Sin Selenium, las pruebas se omiten (abrir_navegador).
    webdriver = None
    By = EC = Keys = Select = WebDriverWait = None
    TimeoutException = Exception

ESPERA_SEGUNDOS = 10
ANCHO, ALTO = 1366, 900
NAVEGADORES = ("chrome", "edge", "firefox")


def activada(variable):
    valor = os.environ.get(variable, "").strip().lower()
    return valor in {"1", "true", "si", "sí", "yes"}


def ya_no_esta(elemento):
    """
    Condición de espera: el elemento dejó de existir porque cargó otra
    página. Además de StaleElementReferenceException (lo que revisa
    staleness_of), Chrome 158 a veces responde «Node with given id does
    not belong to the document»: se acepta cualquier error del elemento.
    """
    def condicion(_navegador):
        try:
            elemento.is_enabled()
        except Exception:
            return True
        return False
    return condicion


def crear_navegador(nombre, visible=False):
    """
    Abre Chrome, Edge o Firefox. Selenium Manager ubica el driver.

    Se pide «reducir el movimiento»: Bootstrap desactiva el desplazamiento
    suave y las animaciones, que hacen fallar los clics porque la página
    sigue moviéndose cuando Selenium hace clic.
    """
    if nombre == "firefox":
        opciones = webdriver.FirefoxOptions()
        if not visible:
            opciones.add_argument("-headless")
        opciones.set_preference("intl.accept_languages", "es-CL, es")
        opciones.set_preference("ui.prefersReducedMotion", 1)
        navegador = webdriver.Firefox(options=opciones)
        navegador.set_window_size(ANCHO, ALTO)
        return navegador

    if nombre == "edge":
        opciones, clase = webdriver.EdgeOptions(), webdriver.Edge
    else:
        opciones, clase = webdriver.ChromeOptions(), webdriver.Chrome
    if not visible:
        opciones.add_argument("--headless=new")
    opciones.add_argument(f"--window-size={ANCHO},{ALTO}")
    opciones.add_argument("--lang=es-CL")
    opciones.add_argument("--force-prefers-reduced-motion")
    if os.environ.get("GITHUB_ACTIONS") == "true":
        # Opciones habituales en las máquinas temporales de integración
        # continua. El navegador solo visita el servidor de prueba local.
        opciones.add_argument("--no-sandbox")
        opciones.add_argument("--disable-dev-shm-usage")
    # Permite leer los errores de la consola de JavaScript.
    opciones.set_capability("goog:loggingPrefs", {"browser": "ALL"})
    return clase(options=opciones)


def abrir_navegador():
    """
    Abre el navegador de SGR_NAVEGADOR o el primero disponible. Si no hay
    ninguno, omite las pruebas; con SGR_SELENIUM_OBLIGATORIO=1, falla.
    """
    obligatorio = activada("SGR_SELENIUM_OBLIGATORIO")

    if webdriver is None:
        mensaje = "Selenium no está instalado: pip install -r requirements-pruebas.txt"
        if obligatorio:
            raise RuntimeError(mensaje)
        raise unittest.SkipTest(mensaje)

    pedido = os.environ.get("SGR_NAVEGADOR", "").strip().lower()
    if pedido and pedido not in NAVEGADORES:
        raise ValueError(
            f"SGR_NAVEGADOR debe ser {', '.join(NAVEGADORES)}; se recibió «{pedido}»."
        )

    fallas = []
    for nombre in (pedido,) if pedido else NAVEGADORES:
        try:
            return crear_navegador(nombre, visible=activada("SGR_NAVEGADOR_VISIBLE"))
        except Exception as error:  # navegador o driver no disponibles
            detalle = (str(error).strip().splitlines() or [""])[0][:200]
            fallas.append(f"{nombre}: {type(error).__name__} {detalle}".strip())

    mensaje = "No se pudo abrir un navegador para Selenium (" + "; ".join(fallas) + ")."
    if obligatorio:
        raise RuntimeError(mensaje)
    raise unittest.SkipTest(mensaje)


@tag("selenium")
class PruebaNavegador(StaticLiveServerTestCase):
    """Servidor de prueba y un navegador que comparten las pruebas de la clase."""

    navegador = None

    @classmethod
    def setUpClass(cls):
        cls.navegador = abrir_navegador()
        try:
            super().setUpClass()
        except Exception:
            cls.navegador.quit()
            raise
        # Las limpiezas corren en orden inverso: el navegador se cierra
        # antes que el servidor, sin dejar conexiones abiertas que luego
        # usen la base de datos (igual que SeleniumTestCase de Django).
        cls.addClassCleanup(cls.navegador.quit)

    def setUp(self):
        super().setUp()
        # Los intentos fallidos de inicio de sesión quedan en la caché
        # (tabla sgr_cache), que no se vacía entre una prueba y otra.
        cache.clear()
        self.navegador.set_window_size(ANCHO, ALTO)
        self.ir("/seguridad/login/")
        self.navegador.delete_all_cookies()
        self.errores_de_consola()  # descarta los de la prueba anterior

    def tearDown(self):
        if self.fallo():
            self.guardar_captura()
        super().tearDown()

    def fallo(self):
        """¿Esta prueba (o una de sus subpruebas) ya registró un error o una falla?"""
        resultado = getattr(getattr(self, "_outcome", None), "result", None)
        problemas = list(getattr(resultado, "errors", [])) + list(
            getattr(resultado, "failures", [])
        )
        return any(getattr(prueba, "test_case", prueba) is self for prueba, _ in problemas)

    # ------------------------------------------------------------
    # Navegación
    # ------------------------------------------------------------

    def ir(self, ruta):
        self.navegador.get(self.live_server_url + ruta)

    def ruta_actual(self):
        return urlparse(self.navegador.current_url).path

    def esperar(self, condicion, segundos=ESPERA_SEGUNDOS):
        return WebDriverWait(self.navegador, segundos).until(condicion)

    def esperar_ruta(self, ruta):
        try:
            self.esperar(lambda navegador: urlparse(navegador.current_url).path == ruta)
        except TimeoutException:
            self.fail(
                f"Se esperaba llegar a {ruta}, pero el navegador quedó en "
                f"{self.navegador.current_url}"
            )

    # ------------------------------------------------------------
    # Elementos de la página
    # ------------------------------------------------------------

    def elemento(self, selector):
        try:
            return self.esperar(
                EC.presence_of_element_located((By.CSS_SELECTOR, selector))
            )
        except TimeoutException:
            self.fail(f"No apareció «{selector}» en {self.ruta_actual()}")

    def visible(self, selector):
        try:
            return self.esperar(
                EC.visibility_of_element_located((By.CSS_SELECTOR, selector))
            )
        except TimeoutException:
            self.fail(f"«{selector}» no se hizo visible en {self.ruta_actual()}")

    def elementos(self, selector):
        return self.navegador.find_elements(By.CSS_SELECTOR, selector)

    def texto(self, selector="body"):
        return self.elemento(selector).text

    def esperar_texto(self, selector, texto):
        try:
            self.esperar(
                EC.text_to_be_present_in_element((By.CSS_SELECTOR, selector), texto)
            )
        except TimeoutException:
            self.fail(
                f"«{texto}» no apareció en «{selector}». Se ve: "
                f"{self.texto(selector)[:300]!r}"
            )

    def siguiente(self, elemento):
        """Elemento inmediatamente posterior (los avisos que agrega el JavaScript)."""
        return elemento.find_element(By.XPATH, "following-sibling::*[1]")

    # ------------------------------------------------------------
    # Formularios
    # ------------------------------------------------------------

    def campo(self, nombre):
        return self.elemento(f"[name='{nombre}']")

    def valor(self, nombre):
        return self.campo(nombre).get_attribute("value")

    def escribir(self, nombre, texto):
        campo = self.campo(nombre)
        campo.clear()
        campo.send_keys(texto)
        return campo

    def elegir(self, nombre, texto):
        """Elige la opción de la lista cuyo texto contiene «texto»."""
        lista = Select(self.campo(nombre))
        for opcion in lista.options:
            if texto in opcion.text:
                lista.select_by_visible_text(opcion.text)
                return
        self.fail(
            f"La lista «{nombre}» no tiene «{texto}»: "
            f"{[opcion.text for opcion in lista.options]}"
        )

    def poner_fecha(self, nombre, fecha):
        """
        Un <input type="date"> se escribe distinto según el idioma del
        navegador. Se asigna el valor ISO (aaaa-mm-dd), que es el que el
        navegador envía, y se avisa el cambio a la página.
        """
        self.navegador.execute_script(
            "arguments[0].value = arguments[1];"
            "arguments[0].dispatchEvent(new Event('input', {bubbles: true}));"
            "arguments[0].dispatchEvent(new Event('change', {bubbles: true}));",
            self.campo(nombre),
            fecha.isoformat(),
        )

    def enviar(self, nombre_campo):
        """Hace clic en el botón de envío del formulario que contiene ese campo."""
        boton = self.campo(nombre_campo).find_element(
            By.XPATH, "./ancestor::form//button[@type='submit']"
        )
        self.navegador.execute_script(
            "arguments[0].scrollIntoView({block: 'center', behavior: 'instant'});", boton
        )
        boton.click()
        self.esperar(ya_no_esta(boton))  # se cargó la respuesta

    # ------------------------------------------------------------
    # Sesión
    # ------------------------------------------------------------

    def iniciar_sesion(self, usuario, clave=CLAVE):
        """Inicia sesión desde el formulario, con RUT o correo."""
        self.ir("/seguridad/login/")
        self.escribir("username", usuario)
        self.escribir("password", clave)
        self.enviar("password")

    def cerrar_sesion(self):
        boton = self.visible("button.sgr-salir")
        boton.click()
        self.esperar(ya_no_esta(boton))

    # ------------------------------------------------------------
    # Diagnóstico
    # ------------------------------------------------------------

    def errores_de_consola(self):
        """
        Errores de JavaScript y archivos que no cargaron desde la última
        lectura. Chrome y Edge los entregan; en Firefox devuelve [].
        """
        try:
            registros = self.navegador.get_log("browser")
        except Exception:
            return []
        return [
            registro["message"]
            for registro in registros
            if registro.get("level") == "SEVERE"
            and "favicon.ico" not in registro["message"]
        ]

    def guardar_captura(self):
        carpeta = os.environ.get("SGR_CAPTURAS", "").strip()
        if not carpeta:
            return
        destino = Path(carpeta)
        destino.mkdir(parents=True, exist_ok=True)
        nombre = self.id().split(".", 1)[-1]
        try:
            self.navegador.save_screenshot(str(destino / f"{nombre}.png"))
            (destino / f"{nombre}.html").write_text(
                self.navegador.page_source, encoding="utf-8"
            )
        except Exception:
            pass  # la captura no debe ocultar el error de la prueba
