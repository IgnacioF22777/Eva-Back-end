# Pruebas de navegador con Selenium

Las pruebas de Django (`django.test.Client`) revisan lo que responde el
servidor, pero no abren un navegador. Por eso no detectan, por ejemplo, un
error de JavaScript, un botón que no responde o un menú que no se abre en el
celular.

Las pruebas de `pruebas_e2e/` usan **Selenium**. Levantan el SGR en un
servidor temporal y lo recorren con Chrome, Edge o Firefox como lo haría una
persona: inician sesión, usan el menú, llenan formularios y revisan lo que
aparece en pantalla.

- Usan la configuración de pruebas (`config.settings_pruebas`, SQLite en
  memoria) y crean sus propios datos, que se borran al terminar.
- **No se conectan al servidor de AWS**, y no deben apuntarse a él, porque
  crean y borran registros.
- Las cuentas de prueba y su clave solo existen en esa base temporal.

## Casos cubiertos

| Caso | Qué comprueba |
|---|---|
| CP-E2E-001 | Iniciar sesión con RUT lleva al panel del perfil y no hay errores de JavaScript. |
| CP-E2E-002 | También se puede iniciar sesión con el correo. |
| CP-E2E-003 | Con una clave incorrecta aparece el error y no se abre la sesión. |
| CP-E2E-004 | Cerrar sesión vuelve al inicio público, y una página protegida vuelve a pedir el login. |
| CP-E2E-005 | Después del login se vuelve a la página que se había pedido. |
| CP-E2E-006 | Tras 5 intentos fallidos, la cuenta se bloquea aunque después se escriba la clave correcta. |
| CP-E2E-010 | Cada perfil ve en el menú solo las opciones que le corresponden. |
| CP-E2E-011 | Una dirección sin permiso muestra la página 403, incluso si se escribe a mano. |
| CP-E2E-012 | El menú marca la página actual y abre su grupo (JavaScript). |
| CP-E2E-013 | Todas las páginas del menú de los 3 perfiles cargan sin error 500 ni errores de JavaScript, con datos de ejemplo. |
| CP-E2E-014 | En un celular (390 × 844) el menú se abre con su botón y permite navegar. |
| CP-E2E-020 | Registrar una actividad desde el formulario: mensaje con su código, a nombre de quien la registró. |
| CP-E2E-021 | El contador de caracteres del detalle funciona y el navegador no deja pasar de 1.000. |
| CP-E2E-022 | Al escribir el RUT de un vecino registrado se completan su nombre y teléfono. |
| CP-E2E-023 | El autocompletado no borra lo que ya escribió la persona. |
| CP-E2E-024 | No revela vecinos de otra delegación. |
| CP-E2E-025 | La búsqueda del tubo filtra mientras se escribe, sin recargar la página. |
| CP-E2E-026 | Una evidencia en un formato no permitido (.txt) se rechaza y no se guarda nada. |
| CP-E2E-030 | El Administrador crea un trimestre dentro del período anual. |
| CP-E2E-031 | Un período cuyas fechas se cruzan con otro se rechaza con un mensaje (H-02). |
| CP-E2E-032 | El Coordinador ve los períodos, pero no tiene el botón ni la página para crearlos. |

## Requisitos

- Python 3.13, con las dependencias del proyecto y Selenium:

  ```bash
  pip install -r requirements-pruebas.txt
  ```

- Google Chrome, Microsoft Edge o Firefox instalado. La primera vez,
  Selenium Manager descarga el *driver* que corresponde al navegador, así
  que se necesita conexión a internet.

`requirements-pruebas.txt` incluye `requirements.txt` y agrega Selenium. No
se instala en el servidor.

## Cómo ejecutarlas

Desde la raíz del repositorio:

```bash
python manage.py test pruebas_e2e --settings=config.settings_pruebas
```

Todas las pruebas de navegador llevan la etiqueta `selenium`:

- `--tag selenium` ejecuta solo las de navegador.
- `--exclude-tag selenium` ejecuta todo lo demás.

Variables de entorno opcionales:

| Variable | Para qué sirve |
|---|---|
| `SGR_NAVEGADOR` | `chrome`, `edge` o `firefox`. Sin ella se usa el primero que funcione, en ese orden. |
| `SGR_NAVEGADOR_VISIBLE=1` | Muestra la ventana del navegador mientras corre la prueba (útil para una demostración). |
| `SGR_CAPTURAS=capturas_selenium` | Si una prueba falla, guarda una captura y el HTML de la página en esa carpeta. Git ignora la carpeta. |
| `SGR_SELENIUM_OBLIGATORIO=1` | Si falta Selenium o el navegador, las pruebas fallan en vez de omitirse. |

Ejemplo en PowerShell, viendo el navegador y con una sola clase de pruebas:

```powershell
$env:SGR_NAVEGADOR_VISIBLE = "1"
python manage.py test pruebas_e2e.test_e2e_actividades --settings=config.settings_pruebas
Remove-Item Env:SGR_NAVEGADOR_VISIBLE
```

Si Selenium no está instalado o no hay navegador, las pruebas se omiten
(«skipped») y el resto de la batería sigue funcionando igual.

## En GitHub Actions

El workflow `Pruebas` tiene dos jobs:

- **Django (Python 3.13)**: la batería de siempre, sin las pruebas de
  navegador (`--exclude-tag selenium`).
- **Selenium (Chrome sin ventana)**: instala `requirements-pruebas.txt` y
  ejecuta `--tag selenium` con el Chrome que trae la máquina de GitHub.
  - Usa `SGR_SELENIUM_OBLIGATORIO=1` para no quedar en verde si Chrome no
    abre.
  - Si algo falla, sube las capturas como artefacto `capturas-selenium`
    (se guardan 7 días).

## Cómo agregar una prueba

1. Crea `pruebas_e2e/test_e2e_<tema>.py` con una clase que herede de
   `PruebaNavegador` (`pruebas_e2e/base.py`).
2. Crea los datos en `setUp` con las funciones de `pruebas_e2e/datos.py`, o
   agrega ahí las que falten. Usa solo datos inventados.
3. Usa las ayudas de la clase base:
   - `iniciar_sesion` y `cerrar_sesion`;
   - `ir` y `esperar_ruta`;
   - `escribir`, `elegir`, `poner_fecha` y `enviar`;
   - `texto`, `visible` y `esperar_texto`;
   - `errores_de_consola`.
4. Espera a que la página cambie con `esperar(...)` y nunca con
   `time.sleep`: así la prueba no depende de la velocidad del equipo.
5. Numera el caso como CP-E2E-0xx y agrégalo a la tabla de arriba.

## Resultados del 11-12-2026

| Navegador | Resultado |
|---|---|
| Chrome 158, sin ventana (Windows 11) | 21 de 21 OK, 44,7 s |
| Edge 158, sin ventana (Windows 11) | 21 de 21 OK, 48,2 s |

Para comprobar que las pruebas detectan fallas de verdad, se rompió el
código a propósito tres veces y en cada caso la prueba falló:

| Cambio provocado | Prueba que lo detectó |
|---|---|
| El menú deja de marcar la página actual | CP-E2E-012 |
| La búsqueda del tubo recarga la página en vez de pedir solo las filas | CP-E2E-025 |
| Un error de JavaScript en todas las páginas | CP-E2E-013, en los 3 perfiles |

## Limitaciones

- Corren contra un servidor temporal con SQLite, no contra Nginx, Gunicorn
  y MariaDB. La verificación del servidor real está en la guía de
  instalación (B8).
- Firefox es compatible, pero no se probó (no estaba instalado). Además,
  no entrega los errores de la consola, así que en Firefox esa revisión
  se omite.
- No cubren la aplicación SGR Móvil (Android) ni el contenido de las
  descargas en Excel o PDF.
