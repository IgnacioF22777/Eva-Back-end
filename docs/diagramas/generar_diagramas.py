"""
Genera los diagramas SVG de la documentación del SGR (EVA 4).

Uso (desde la raíz del repositorio):
    python docs/diagramas/generar_diagramas.py

Escribe despliegue_aws.svg, secuencia_sgr_movil.svg,
flujo_cambios_despliegue.svg, arquitectura_logica.svg y
modelo_datos_nucleo.svg en esta misma carpeta. No usa librerías
externas: cada diagrama es una función con sus coordenadas. Al cambiar la
arquitectura, actualiza los textos y la fecha de «Estado verificado».
"""
import html
import os
import sys

DESTINO = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
FUENTE = "Segoe UI, Arial, Helvetica, sans-serif"
TINTA = "#263238"
GRIS = "#546E7A"
FLECHA = "#37474F"


def esc(texto):
    return html.escape(texto, quote=True)


class Lienzo:
    def __init__(self, ancho, alto, titulo):
        self.ancho, self.alto = ancho, alto
        self.titulo = titulo
        self.partes = []

    def add(self, s):
        self.partes.append(s)

    def guardar(self, nombre):
        cabeza = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.ancho}" height="{self.alto}" '
            f'viewBox="0 0 {self.ancho} {self.alto}" font-family="{FUENTE}" role="img" '
            f'aria-label="{esc(self.titulo)}">\n<title>{esc(self.titulo)}</title>\n'
            '<defs>\n'
            f'<marker id="punta" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" '
            f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{FLECHA}"/></marker>\n'
            f'<marker id="punta-abierta" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" '
            f'orient="auto"><path d="M0,0 L10,5 L0,10" fill="none" stroke="{FLECHA}" stroke-width="1.6"/></marker>\n'
            '</defs>\n'
            f'<rect width="{self.ancho}" height="{self.alto}" fill="#FFFFFF"/>\n'
        )
        ruta = os.path.join(DESTINO, nombre)
        with open(ruta, "w", encoding="utf-8", newline="\n") as archivo:
            archivo.write(cabeza + "\n".join(self.partes) + "\n</svg>\n")
        print("ok", ruta)


def texto(c, x, y, s, tam=12, peso="normal", color=TINTA, ancla="start", cursiva=False):
    estilo = ' font-style="italic"' if cursiva else ""
    c.add(f'<text x="{x}" y="{y}" font-size="{tam}" font-weight="{peso}" fill="{color}" '
          f'text-anchor="{ancla}"{estilo}>{esc(s)}</text>')


def bloque_texto(c, x, y, w, h, titulo, lineas, centrado, tam_titulo=13, tam_linea=11.5,
                 colores=None, margen=12):
    alto_total = (tam_titulo + 6 if titulo else 0) + len(lineas) * (tam_linea + 6) - 6
    yy = y + (h - alto_total) / 2 + tam_titulo * 0.82 if titulo else y + (h - alto_total) / 2 + tam_linea * 0.82
    cx = x + w / 2
    ancla = "middle" if centrado else "start"
    xx = cx if centrado else x + margen
    if titulo:
        texto(c, xx, round(yy, 1), titulo, tam=tam_titulo, peso="bold", ancla=ancla)
        yy += tam_titulo + 6
    for i, linea in enumerate(lineas):
        color = (colores or {}).get(i, GRIS)
        texto(c, xx, round(yy, 1), linea, tam=tam_linea, ancla=ancla, color=color)
        yy += tam_linea + 6


def caja(c, x, y, w, h, relleno, borde, titulo=None, lineas=(), centrado=True, rx=8, grosor=1.5,
         guiones=None, tam_titulo=13, tam_linea=11.5, colores=None):
    trazo = f' stroke-dasharray="{guiones}"' if guiones else ""
    c.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{relleno}" '
          f'stroke="{borde}" stroke-width="{grosor}"{trazo}/>')
    if titulo or lineas:
        bloque_texto(c, x, y, w, h, titulo, list(lineas), centrado, tam_titulo, tam_linea, colores)


def carpeta(c, x, y, w, h, titulo, lineas=(), relleno="#FAFAFA", borde="#90A4AE"):
    pestana = min(64, w * 0.35)
    c.add(f'<rect x="{x}" y="{y}" width="{pestana}" height="12" rx="3" fill="{relleno}" '
          f'stroke="{borde}" stroke-width="1.4"/>')
    c.add(f'<rect x="{x}" y="{y + 8}" width="{w}" height="{h - 8}" rx="4" fill="{relleno}" '
          f'stroke="{borde}" stroke-width="1.4"/>')
    bloque_texto(c, x, y + 8, w, h - 8, titulo, list(lineas), True, 12.5, 11)


def cilindro(c, x, y, w, h, relleno, borde, titulo, lineas, colores=None):
    ry = 16
    c.add(f'<path d="M{x},{y + ry} L{x},{y + h - ry} A{w / 2},{ry} 0 0 0 {x + w},{y + h - ry} '
          f'L{x + w},{y + ry}" fill="{relleno}" stroke="{borde}" stroke-width="1.5"/>')
    c.add(f'<ellipse cx="{x + w / 2}" cy="{y + ry}" rx="{w / 2}" ry="{ry}" fill="{relleno}" '
          f'stroke="{borde}" stroke-width="1.5"/>')
    bloque_texto(c, x, y + 2 * ry, w, h - 3 * ry, titulo, list(lineas), True, 13, 11.5, colores)


def flecha(c, puntos, discontinua=False, punta=True, abierta=False, grosor=1.4, color=FLECHA):
    trazo = ' stroke-dasharray="6 4"' if discontinua else ""
    marca = ""
    if punta:
        marca = ' marker-end="url(#punta-abierta)"' if abierta else ' marker-end="url(#punta)"'
    p = " ".join(f"{x},{y}" for x, y in puntos)
    c.add(f'<polyline points="{p}" fill="none" stroke="{color}" stroke-width="{grosor}"{trazo}{marca}/>')


# ============================================================
# 1. DESPLIEGUE EN AWS
# ============================================================

def despliegue():
    c = Lienzo(1640, 1060, "Diagrama de despliegue del SGR en AWS")
    texto(c, 30, 40, "Diagrama de despliegue (vista física) — SGR en AWS", tam=22, peso="bold")
    texto(c, 30, 64, "Estado verificado en el servidor el 16-12-2026 · desplegado: commit ff3ab86 · main ya está en "
                     "71615e2 (Django 5.2.20, PR #55 y #56), pendiente de despliegue", tam=13, color="#607D8B")

    # Externos
    caja(c, 1330, 12, 260, 84, "#F6F8FA", "#24292F", "GitHub",
         ["repositorio Eva-Back-end", "Actions: pruebas en cada PR"])
    externos = [
        (255, 80, "Usuarios del SGR", ["navegador web", "(3 perfiles)"]),
        (355, 80, "SGR Móvil", ["aplicación Android", "(repositorio aparte)"]),
        (455, 70, "sslip.io (DNS)", ["nombre gratuito del sitio"]),
        (550, 80, "Let's Encrypt", ["autoridad certificadora"]),
        (865, 80, "Equipo del proyecto", ["desarrollo y", "administración"]),
    ]
    for y, h, titulo, lineas in externos:
        caja(c, 30, y, 200, h, "#FFFFFF", "#607D8B", titulo, lineas)

    # Contenedores
    c.add('<rect x="380" y="120" width="1240" height="920" rx="12" fill="#F5F8FC" stroke="#7F93AD" stroke-width="1.5"/>')
    texto(c, 398, 143, "AWS · región us-east-1 (zona us-east-1d) · VPC por defecto · subred pública",
          tam=13, peso="bold", color="#34495E")
    c.add('<rect x="400" y="156" width="1200" height="868" rx="10" fill="none" stroke="#E67E22" '
          'stroke-width="1.6" stroke-dasharray="7 5"/>')
    texto(c, 418, 178, "Grupo de seguridad launch-wizard-1 · abiertos: 22 (SSH), 80 (HTTP, redirige) y "
                       "443 (HTTPS) · cerrados: 3306 y el socket de Gunicorn", tam=12, color="#A04000")
    c.add('<rect x="420" y="192" width="1160" height="816" rx="10" fill="#FFFFFF" stroke="#2C3E50" stroke-width="1.8"/>')
    texto(c, 438, 215, "Instancia EC2 t3.micro · i-0f23821287dc77046 · Amazon Linux 2023.12 · "
                       "IP elástica 44.217.180.71", tam=13, peso="bold", color="#2C3E50")
    texto(c, 438, 234, "2 vCPU · 1 GiB de RAM, sin memoria de intercambio · disco de 8 GB (38 % usado)",
          tam=12, color=GRIS)

    # Columna 1
    caja(c, 450, 260, 340, 160, "#E3F2FD", "#1E88E5", "Nginx 1.30.4",
         ["Puerto 80: redirige (301) a HTTPS", "Puerto 443: TLS (Let's Encrypt) y HTTP/2",
          "/static/ → staticfiles/", "/ → socket de Gunicorn", "Archivos de hasta 30 MB"], centrado=False)
    carpeta(c, 450, 455, 200, 52, "staticfiles/", ["archivos estáticos"])
    caja(c, 450, 545, 340, 90, "#F3E5F5", "#8E24AA", "certbot-renew.timer",
         ["Renueva el certificado (vence 22-02-2027)", "y recarga Nginx"])
    caja(c, 450, 700, 340, 90, "#FFF8E1", "#F9A825", "phpMyAdmin (PHP-FPM)",
         ["Solo desde 127.0.0.1:", "se usa por un túnel SSH"])
    caja(c, 450, 860, 340, 90, "#ECEFF1", "#546E7A", "OpenSSH · puerto 22",
         ["Usuario ec2-user con llave .pem", "despliegue y administración"])
    flecha(c, [(550, 420), (550, 455)])
    flecha(c, [(730, 545), (730, 422)])
    texto(c, 738, 488, "recarga", tam=11, color=GRIS)
    flecha(c, [(620, 860), (620, 792)])
    texto(c, 628, 830, "túnel SSH", tam=11, color=GRIS)

    # Columna 2
    caja(c, 900, 260, 420, 430, "#E8F5E9", "#43A047")
    texto(c, 916, 284, "Gunicorn 23.0.0 · 3 workers", tam=13, peso="bold")
    texto(c, 916, 302, "servicio systemd gunicorn.service", tam=11.5, color=GRIS)
    caja(c, 918, 318, 384, 356, "#FFFFFF", "#81C784", rx=6)
    texto(c, 932, 340, "Django 5.2.19 LTS · Python 3.13.15 (venv313)", tam=12.5, peso="bold")
    texto(c, 932, 358, "API REST: DRF + Simple JWT · Swagger en /api/swagger/", tam=11, color=GRIS)
    apps = [
        "apiAPP", "actividadesAPP", "alertasAPP", "atencionSocialAPP", "beneficiosAPP", "comunidadAPP",
        "delegacionesAPP", "emergenciasTerritorialesAPP", "matrizAPP", "oficinaPartesAPP",
        "organizacionesAPP", "puntajeEquipoAPP", "reportesCiudadanosAPP", "seguridadAPP",
        "sgr_maestrosAPP", "tubo_gestionAPP",
    ]
    for i, app in enumerate(apps):
        fila, col = divmod(i, 2)
        x = 932 if col == 0 else 1116
        y = 372 + fila * 36
        destacada = app == "apiAPP"
        c.add(f'<rect x="{x}" y="{y}" width="172" height="30" rx="5" '
              f'fill="{"#C8E6C9" if destacada else "#F1F8E9"}" stroke="#A5D6A7" stroke-width="1"/>')
        texto(c, x + 86, y + 19.5, app, tam=10.5, ancla="middle", peso="bold" if destacada else "normal")
    flecha(c, [(790, 340), (900, 340)])
    texto(c, 845, 318, "socket Unix", tam=10.5, ancla="middle", color=GRIS)
    texto(c, 845, 331, "Eva-Back-end.sock", tam=10.5, ancla="middle", color=GRIS)
    cilindro(c, 900, 740, 420, 190, "#FFF3E0", "#FB8C00", "MariaDB 10.5.29",
             ["127.0.0.1:3306 (no expuesto a internet)", "base de datos evaluacion_db",
              "sin soporte de seguridad desde el 24-06-2025"], colores={2: "#C62828"})
    flecha(c, [(1110, 690), (1110, 740)])
    texto(c, 1120, 720, "mysqlclient · :3306", tam=11, color=GRIS)
    flecha(c, [(790, 772), (900, 772)])
    texto(c, 845, 764, "SQL", tam=11, ancla="middle", color=GRIS)

    # Columna 3
    carpeta(c, 1360, 260, 200, 92, "~/Eva-Back-end", ["repositorio Git (main)", "desplegado: ff3ab86"])
    carpeta(c, 1360, 390, 200, 66, ".env (permisos 600)", ["configuración y secretos"])
    carpeta(c, 1360, 490, 200, 66, "media/", ["evidencias subidas"])
    carpeta(c, 1360, 740, 200, 190, "Respaldos",
            ["~/backups", "~/respaldos_sgr/<fecha>", "manuales, antes de cada", "despliegue; guardados",
             "solo en esta instancia"])
    flecha(c, [(1460, 96), (1460, 258)])
    texto(c, 1468, 147, "git pull (despliegue)", tam=11, color=GRIS)
    flecha(c, [(1320, 423), (1360, 423)], discontinua=True)
    flecha(c, [(1320, 523), (1360, 523)], discontinua=True)
    flecha(c, [(1320, 835), (1360, 835)], discontinua=True)
    texto(c, 1340, 827, "dump", tam=9.5, ancla="middle", color=GRIS)
    flecha(c, [(1460, 556), (1460, 738)], discontinua=True)
    texto(c, 1468, 650, "tar.gz", tam=10.5, color=GRIS)

    # Conexiones desde afuera
    flecha(c, [(230, 295), (450, 295)])
    texto(c, 240, 286, "HTTPS 443", tam=11, color=GRIS)
    texto(c, 240, 311, "44-217-180-71.sslip.io", tam=10.5, color=GRIS)
    flecha(c, [(230, 395), (450, 395)])
    texto(c, 240, 386, "HTTPS 443 · API + JWT", tam=11, color=GRIS)
    flecha(c, [(230, 490), (420, 490)], discontinua=True)
    texto(c, 240, 481, "nombre → IP elástica", tam=11, color=GRIS)
    flecha(c, [(230, 590), (450, 590)])
    texto(c, 240, 581, "certificado", tam=11, color=GRIS)
    texto(c, 240, 606, "(valida por :80)", tam=11, color=GRIS)
    flecha(c, [(230, 905), (450, 905)])
    texto(c, 240, 896, "SSH · llave .pem", tam=11, color=GRIS)

    # Leyenda
    flecha(c, [(30, 990), (70, 990)])
    texto(c, 78, 994, "comunicación", tam=11, color=GRIS)
    flecha(c, [(30, 1014), (70, 1014)], discontinua=True)
    texto(c, 78, 1018, "lectura, copia o resolución", tam=11, color=GRIS)
    c.guardar("despliegue_aws.svg")


# ============================================================
# 2. SECUENCIA DE SGR MÓVIL
# ============================================================

def mensaje(c, x1, x2, y, lineas, respuesta=False):
    flecha(c, [(x1, y), (x2, y)], discontinua=respuesta, abierta=respuesta)
    cx = (x1 + x2) / 2
    for i, linea in enumerate(reversed(lineas)):
        texto(c, cx, y - 7 - i * 14, linea, tam=11.5, ancla="middle")


def secuencia():
    c = Lienzo(1400, 1190, "Secuencia de inicio de sesión de SGR Móvil y paso a la web")
    texto(c, 30, 40, "Secuencia: inicio de sesión de SGR Móvil y paso a la web", tam=22, peso="bold")
    texto(c, 30, 64, "HTTPS · tokens JWT (Simple JWT): acceso 30 minutos y renovación 8 horas · "
                     "estado al 16-12-2026", tam=13, color="#607D8B")
    X_FUN, X_APP, X_SRV, X_BD = 110, 420, 960, 1270
    participantes = [
        (X_FUN, 160, "Funcionario", "usuario del SGR"),
        (X_APP, 200, "SGR Móvil", "Android (app y WebView)"),
        (X_SRV, 240, "Servidor SGR", "Nginx + Django (apiAPP)"),
        (X_BD, 180, "MariaDB", "evaluacion_db"),
    ]
    for x, w, titulo, linea in participantes:
        c.add(f'<line x1="{x}" y1="140" x2="{x}" y2="1150" stroke="#90A4AE" stroke-width="1.2" stroke-dasharray="5 5"/>')
    marcos = [
        (160, 525, "1. Inicio de sesión en la aplicación"),
        (545, 830, "2. Abrir pantallas web sin volver a pedir la contraseña"),
        (850, 1000, "3. Descargar una evidencia"),
        (1020, 1145, "4. Cuando vence el token de acceso (30 minutos)"),
    ]
    for y1, y2, titulo in marcos:
        c.add(f'<rect x="40" y="{y1}" width="1330" height="{y2 - y1}" rx="6" fill="none" stroke="#B0BEC5" stroke-width="1.2"/>')
        ancho = len(titulo) * 7.1 + 24
        c.add(f'<path d="M40,{y1 + 6} Q40,{y1} 46,{y1} L{40 + ancho},{y1} L{40 + ancho},{y1 + 14} '
              f'L{40 + ancho - 10},{y1 + 24} L40,{y1 + 24} Z" fill="#ECEFF1" stroke="#B0BEC5" stroke-width="1.2"/>')
        texto(c, 52, y1 + 17, titulo, tam=12, peso="bold")
    for x, w, titulo, linea in participantes:
        caja(c, x - w / 2, 86, w, 54, "#FFFFFF", "#455A64", titulo, [linea], tam_titulo=13, tam_linea=11)

    mensaje(c, X_FUN, X_APP, 215, ["1. RUT o correo y contraseña"])
    mensaje(c, X_APP, X_SRV, 265, ["2. POST /api/token/ con usuario y contraseña"])
    mensaje(c, X_SRV, X_BD, 315, ["3. Valida la cuenta, la contraseña", "y los intentos fallidos"])
    mensaje(c, X_BD, X_SRV, 365, ["cuenta activa con perfil"], respuesta=True)
    mensaje(c, X_SRV, X_APP, 425, ["4. 200: token de acceso (30 min) y de renovación (8 h)",
                                   "401 si los datos no son válidos · 429 tras 5 intentos (bloqueo de 15 min)"],
            respuesta=True)
    mensaje(c, X_APP, X_SRV, 470, ["5. GET /api/yo/ con «Authorization: Bearer <acceso>»"])
    mensaje(c, X_SRV, X_APP, 508, ["6. 200: nombre, perfil y delegación"], respuesta=True)

    mensaje(c, X_APP, X_SRV, 600, ["7. POST /api/sesion-web/ con Bearer <acceso>",
                                   "(no envía usuario ni contraseña)"])
    flecha(c, [(X_SRV, 625), (X_SRV + 40, 625), (X_SRV + 40, 660), (X_SRV + 2, 660)])
    for i, linea in enumerate(["8. Valida el token: firma, vencimiento,", "cuenta activa y perfil, y crea la sesión",
                               "web con el mismo vencimiento del token"]):
        texto(c, X_SRV + 50, 636 + i * 15, linea, tam=11.5)
    mensaje(c, X_SRV, X_APP, 735, ["9. 204 + cookies de sesión y CSRF (Secure, HttpOnly), sin caché",
                                   "401 si el token no sirve · 403 si la cuenta no tiene perfil"], respuesta=True)
    mensaje(c, X_APP, X_SRV, 772, ["10. GET de las pantallas web con la cookie de sesión"])
    mensaje(c, X_SRV, X_APP, 812, ["11. HTML con los permisos y la delegación del usuario"], respuesta=True)

    mensaje(c, X_APP, X_SRV, 900, ["12. GET /api/adjuntos/{id}/descargar/ con Bearer <acceso>"])
    mensaje(c, X_SRV, X_BD, 945, ["13. Permiso para ver avances", "y ámbito del compromiso"])
    mensaje(c, X_SRV, X_APP, 985, ["14. 200 archivo · 403 fuera de su delegación · 404 si no existe"],
            respuesta=True)

    mensaje(c, X_APP, X_SRV, 1070, ["15. POST /api/token/refresh/ con el token de renovación"])
    mensaje(c, X_SRV, X_APP, 1128, ["16. 200: nuevo token de acceso",
                                    "401 si cambió la contraseña o se desactivó la cuenta: volver al paso 1"],
            respuesta=True)
    texto(c, 40, 1176, "Fuente: apiAPP/sesion_web.py, apiAPP/views.py (ObtenerTokenView), "
                       "tubo_gestionAPP/api_adjuntos.py y SIMPLE_JWT en config/settings.py.",
          tam=11, color="#78909C")
    c.guardar("secuencia_sgr_movil.svg")


# ============================================================
# 3. FLUJO DE CAMBIOS Y DESPLIEGUE
# ============================================================

def flujo():
    c = Lienzo(1500, 920, "Flujo de cambios y despliegue del SGR")
    texto(c, 30, 40, "Flujo de cambios y despliegue del SGR", tam=22, peso="bold")
    texto(c, 30, 64, "Plan de mantención, sección 6 · guía de instalación, Parte C", tam=13, color="#607D8B")
    carriles = [
        (90, 300, "#F7F9FC", "#D0D7E2", "1. Desarrollo y revisión (GitHub)"),
        (320, 520, "#F4FAF4", "#CFE3CF", "2. Despliegue en el servidor, en este orden (líder técnico)"),
        (540, 900, "#FFFAF2", "#EEDDC4", "3. Verificación y cierre"),
    ]
    for y1, y2, relleno, borde, titulo in carriles:
        c.add(f'<rect x="20" y="{y1}" width="1460" height="{y2 - y1}" rx="10" fill="{relleno}" '
              f'stroke="{borde}" stroke-width="1.2"/>')
        texto(c, 36, y1 + 22, titulo, tam=13, peso="bold", color="#34495E")

    pasos = [
        ("Solicitud", ["issue en GitHub", "con prioridad"], "#FFFFFF"),
        ("Rama desde main", ["fix/ · feat/ · docs/ · test/"], "#FFFFFF"),
        ("Cambio + prueba", ["cada corrección trae", "la prueba que la detecta"], "#FFFFFF"),
        ("Pull Request", ["declara migraciones,", "dependencias y .env"], "#FFFFFF"),
        ("GitHub Actions", ["check · migraciones", "batería completa"], "#E8F5E9"),
        ("Revisión", ["por otra persona;", "migraciones probadas", "en una copia con datos"], "#FFFFFF"),
        ("Fusión a main", ["la hace el", "líder técnico"], "#FFFFFF"),
    ]
    xs = [36 + i * 208 for i in range(7)]
    for x, (titulo, lineas, relleno) in zip(xs, pasos):
        caja(c, x, 170, 180, 80, relleno, "#546E7A", titulo, lineas, tam_linea=11)
    for x in xs[:-1]:
        flecha(c, [(x + 180, 210), (x + 206, 210)])
    c.add('<circle cx="126" cy="133" r="9" fill="#263238"/>')
    flecha(c, [(126, 142), (126, 168)])
    flecha(c, [(xs[4] + 90, 170), (xs[4] + 90, 152), (xs[2] + 100, 152), (xs[2] + 100, 168)])
    texto(c, (xs[2] + xs[4]) / 2 + 95, 147, "falla: corregir", tam=11, ancla="middle", color="#C62828")
    flecha(c, [(xs[5] + 90, 170), (xs[5] + 90, 134), (xs[2] + 80, 134), (xs[2] + 80, 168)])
    texto(c, (xs[2] + xs[5]) / 2 + 85, 129, "cambios pedidos", tam=11, ancla="middle", color="#C62828")
    flecha(c, [(xs[6] + 90, 250), (xs[6] + 90, 285), (28, 285), (28, 420), (34, 420)])
    texto(c, 700, 280, "versión aprobada en main", tam=11, ancla="middle", color=GRIS)

    despliegue_pasos = [
        ("1. Respaldo", ["base de datos y", "commit anterior"]),
        ("2. git pull", ["--ff-only origin main"]),
        ("3. pip install", ["-r requirements.txt"]),
        ("4. migrate", ["antes: showmigrations"]),
        ("5. crear_roles", ["permisos por perfil"]),
        ("6. collectstatic", ["--noinput"]),
        ("7. check", ["sin errores"]),
        ("8. Reiniciar", ["Gunicorn, recién", "ahora"]),
    ]
    xs2 = [36 + i * 180 for i in range(8)]
    for x, (titulo, lineas) in zip(xs2, despliegue_pasos):
        relleno = "#FFF3E0" if titulo.startswith("1.") else "#FFFFFF"
        caja(c, x, 380, 160, 80, relleno, "#546E7A", titulo, lineas, tam_linea=11)
    for x in xs2[:-1]:
        flecha(c, [(x + 160, 420), (x + 178, 420)])
    texto(c, 36, 496, "Si el PR trae migraciones o dependencias nuevas, el respaldo es obligatorio y se "
                      "despliega fuera del horario de uso.", tam=11.5, color=GRIS, cursiva=True)

    flecha(c, [(xs2[7] + 80, 460), (xs2[7] + 80, 598)])
    caja(c, 1256, 600, 200, 90, "#FFFFFF", "#546E7A", "Verificación",
         ["B8: direcciones, servicios", "y migraciones", "F2: SGR Móvil"], tam_linea=11)
    c.add('<polygon points="1060,645 1120,605 1180,645 1120,685" fill="#FFFDE7" stroke="#546E7A" stroke-width="1.5"/>')
    texto(c, 1120, 649, "¿Funciona?", tam=12, peso="bold", ancla="middle")
    flecha(c, [(1256, 645), (1182, 645)])
    flecha(c, [(1060, 645), (902, 645)])
    texto(c, 1046, 637, "Sí", tam=12, peso="bold", ancla="end", color="#2E7D32")
    caja(c, 640, 605, 260, 80, "#E8F5E9", "#43A047", "Etiquetar y registrar",
         ["etiqueta de Git y fila en el", "registro de mantenciones (sección 14)"], tam_linea=11)
    flecha(c, [(640, 645), (590, 645)])
    c.add('<circle cx="575" cy="645" r="13" fill="#FFFFFF" stroke="#263238" stroke-width="2"/>')
    c.add('<circle cx="575" cy="645" r="7" fill="#263238"/>')
    flecha(c, [(1120, 685), (1120, 758)])
    texto(c, 1128, 726, "No", tam=12, peso="bold", color="#C62828")
    caja(c, 990, 760, 260, 110, "#FFEBEE", "#E53935", "Volver atrás",
         ["git checkout del commit anterior;", "restaurar el respaldo solo si las",
          "migraciones dañaron datos;", "reiniciar Gunicorn"], tam_linea=11)
    flecha(c, [(990, 815), (902, 815)])
    caja(c, 640, 760, 260, 110, "#FFFFFF", "#E53935", "Registrar el incidente",
         ["causa, solución y mejora", "(plan, secciones 9 y 14)", "y corregir con un PR nuevo"], tam_linea=11)
    flecha(c, [(640, 815), (12, 815), (12, 210), (34, 210)])
    texto(c, 300, 807, "nuevo ciclo de cambio", tam=11, ancla="middle", color=GRIS)
    c.guardar("flujo_cambios_despliegue.svg")


# ============================================================
# 4. ARQUITECTURA LÓGICA POR CAPAS
# ============================================================

def arquitectura():
    c = Lienzo(1500, 1060, "Arquitectura lógica del SGR por capas")
    texto(c, 30, 40, "Arquitectura lógica del SGR (vista por capas)", tam=22, peso="bold")
    texto(c, 30, 64, "Estado al 16-12-2026 · main 71615e2 · 16 aplicaciones Django · dónde corre cada "
                     "parte: diagrama de despliegue", tam=13, color="#607D8B")
    capas = [
        (84, 214, "#F7F9FC", "#D0D7E2", "Clientes"),
        (230, 400, "#F4F8FF", "#C9D6EA", "Presentación y API"),
        (416, 790, "#F4FAF4", "#CFE3CF", "Lógica de negocio (aplicaciones Django)"),
        (806, 990, "#FFFAF2", "#EEDDC4", "Datos"),
    ]
    for y1, y2, relleno, borde, titulo in capas:
        c.add(f'<rect x="20" y="{y1}" width="1180" height="{y2 - y1}" rx="10" fill="{relleno}" '
              f'stroke="{borde}" stroke-width="1.2"/>')
        texto(c, 36, y1 + 20, titulo, tam=13, peso="bold", color="#34495E")

    # Clientes
    caja(c, 60, 112, 340, 88, "#FFFFFF", "#607D8B", "Navegador web",
         ["Administrador, Coordinador y Funcionario", "HTML, Bootstrap y JavaScript"])
    caja(c, 440, 112, 340, 88, "#FFFFFF", "#607D8B", "SGR Móvil (Android)",
         ["inicia sesión con JWT y abre las", "pantallas web con /api/sesion-web/"])
    caja(c, 820, 112, 340, 88, "#FFFFFF", "#607D8B", "Integraciones",
         ["Swagger (/api/swagger/) y", "sistemas municipales futuros"])

    # Presentación y API
    caja(c, 60, 258, 520, 126, "#E3F2FD", "#1E88E5", "Interfaz web (vistas y plantillas Django)",
         ["inicio de sesión y menú según el perfil", "formularios con validación y token CSRF",
          "exportación a Excel (openpyxl) y PDF (reportlab)", "búsqueda en vivo y gráficos del dashboard"])
    caja(c, 620, 258, 540, 126, "#E8EAF6", "#3949AB", "API REST (apiAPP)",
         ["Django REST Framework + Simple JWT", "mantenedores, T1 /api/asignaciones/ y T2 /api/avances/",
          "JSON con códigos HTTP y ámbito por delegación", "documentación OpenAPI 3 con drf-spectacular"])
    flecha(c, [(230, 200), (230, 256)])
    flecha(c, [(560, 200), (560, 228), (400, 228), (400, 256)], discontinua=True)
    flecha(c, [(660, 200), (660, 256)])
    flecha(c, [(990, 200), (990, 256)])
    texto(c, 470, 222, "sesión web", tam=10.5, color=GRIS)
    texto(c, 668, 232, "JWT", tam=10.5, color=GRIS)

    # Lógica de negocio
    dominios = [
        (40, 446, 265, 150, "Seguridad y acceso", ["seguridadAPP", "login con RUT o correo",
                                                     "bloqueo tras 5 intentos", "contraseña temporal",
                                                     "perfiles, cargos y roles"]),
        (325, 446, 265, 150, "Gestión SGR", ["sgr_maestrosAPP", "catálogo de actividades",
                                             "períodos y días computables", "metas por cargo",
                                             "metas por funcionario"]),
        (610, 446, 265, 150, "Registro y verificación", ["actividadesAPP · alertasAPP",
                                                         "registro diario (R1 a R4)", "verificación y evidencias",
                                                         "tubo de seguimiento y Mi matriz", "alertas de registros (R6)"]),
        (895, 446, 265, 150, "Matriz y puntaje", ["matrizAPP · puntajeEquipoAPP", "ausencias (R9)",
                                                  "felicitaciones y reclamos (R8)", "puntaje y semáforo (R10)",
                                                  "dashboard de la delegación"]),
        (40, 616, 360, 120, "Compromisos", ["tubo_gestionAPP", "compromisos y asignación (T1)",
                                            "avances con adjuntos (T2)", "auditoría de correcciones y ediciones"]),
        (420, 616, 360, 120, "Territorio y comunidad", ["delegacionesAPP · comunidadAPP",
                                                        "organizacionesAPP · oficinaPartesAPP",
                                                        "atencionSocialAPP · beneficiosAPP"]),
        (800, 616, 360, 120, "Emergencias y reportes", ["emergenciasTerritorialesAPP",
                                                        "reportesCiudadanosAPP", "pantallas web y API"]),
    ]
    for x, y, w, h, titulo, lineas in dominios:
        caja(c, x, y, w, h, "#FFFFFF", "#43A047", titulo, lineas, tam_linea=11, colores={0: "#1B5E20"})
    caja(c, 40, 748, 1120, 32, "#E8F5E9", "#81C784",
         lineas=["Reglas transversales: ámbito por delegación · separación de funciones (nadie verifica lo que "
                 "cargó) · auditoría de quién registró, corrigió o verificó · validaciones · CSRF y cabeceras "
                 "de seguridad"], tam_linea=11, colores={0: TINTA})
    flecha(c, [(320, 384), (320, 444)])
    flecha(c, [(890, 384), (890, 444)])

    # Datos
    cilindro(c, 60, 836, 380, 140, "#FFF3E0", "#FB8C00", "Base de datos (Django ORM)",
             ["MariaDB 10.5 en el servidor", "SQLite en memoria en las pruebas",
              "migraciones versionadas en Git"])
    carpeta(c, 500, 846, 300, 110, "media/ (archivos subidos)",
            ["evidencias de actividades", "adjuntos de avances", "respaldos de felicitaciones y reclamos"])
    caja(c, 860, 846, 300, 110, "#FFFFFF", "#8D6E63", "Caché en la base (sgr_cache)",
         ["intentos fallidos de inicio de sesión", "compartidos entre los 3 workers", "de Gunicorn"])
    flecha(c, [(250, 790), (250, 834)])
    flecha(c, [(650, 790), (650, 844)])
    flecha(c, [(1010, 790), (1010, 844)])

    # Calidad y operación
    c.add('<rect x="1220" y="84" width="260" height="906" rx="10" fill="#F6F8FA" stroke="#D0D7DE" '
          'stroke-width="1.2"/>')
    texto(c, 1236, 104, "Calidad y operación", tam=13, peso="bold", color="#34495E")
    lateral = [
        (120, 90, "GitHub", ["repositorio y Pull Requests", "revisión por otra persona"]),
        (240, 110, "GitHub Actions", ["check y migraciones", "batería de Django y", "21 pruebas de navegador"]),
        (380, 90, "Servidor AWS EC2", ["Nginx, Gunicorn y MariaDB", "(diagrama de despliegue)"]),
        (500, 90, "Respaldos", ["antes de cada despliegue", "(plan, sección 8)"]),
        (620, 90, "Monitoreo", ["servicios, disco y errores", "(plan, sección 9)"]),
    ]
    for y, h, titulo, lineas in lateral:
        caja(c, 1240, y, 220, h, "#FFFFFF", "#57606A", titulo, lineas, tam_linea=11)
    flecha(c, [(1350, 210), (1350, 238)])
    flecha(c, [(1350, 350), (1350, 378)])
    texto(c, 1358, 368, "despliegue", tam=10.5, color=GRIS)

    flecha(c, [(30, 1022), (70, 1022)])
    texto(c, 78, 1026, "usa o depende de", tam=11, color=GRIS)
    flecha(c, [(220, 1022), (260, 1022)], discontinua=True)
    texto(c, 268, 1026, "sesión web abierta desde SGR Móvil", tam=11, color=GRIS)
    texto(c, 1480, 1026, "Fuente: INSTALLED_APPS, config/urls.py y los modelos de cada aplicación.",
          tam=11, color="#78909C", ancla="end")
    c.guardar("arquitectura_logica.svg")


# ============================================================
# 5. MODELO DE DATOS PRINCIPAL
# ============================================================

NUEVO_EVA4 = "#E65100"


def entidad(c, x, y, nombre, app, campos, w=230, relleno="#E3F2FD", nuevos=(), nueva=False):
    alto = 34 + len(campos) * 17 + 10
    borde = NUEVO_EVA4 if nueva else "#546E7A"
    c.add(f'<rect x="{x}" y="{y}" width="{w}" height="{alto}" rx="6" fill="#FFFFFF" stroke="{borde}" '
          f'stroke-width="{2.2 if nueva else 1.4}"/>')
    c.add(f'<path d="M{x},{y + 6} Q{x},{y} {x + 6},{y} L{x + w - 6},{y} Q{x + w},{y} {x + w},{y + 6} '
          f'L{x + w},{y + 30} L{x},{y + 30} Z" fill="{relleno}" stroke="{borde}" stroke-width="1.2"/>')
    texto(c, x + 10, y + 20, nombre, tam=13, peso="bold", color=NUEVO_EVA4 if nueva else TINTA)
    texto(c, x + w - 8, y + 20, app, tam=9.5, color=GRIS, ancla="end")
    for i, campo in enumerate(campos):
        color = NUEVO_EVA4 if (nueva or campo in nuevos) else TINTA
        texto(c, x + 10, y + 48 + i * 17, campo, tam=11, color=color)
    return alto


def modelo_datos():
    c = Lienzo(1620, 980, "Modelo de datos principal del SGR")
    texto(c, 30, 40, "Modelo de datos principal del SGR", tam=22, peso="bold")
    texto(c, 30, 64, "Tablas propias de la matriz y del tubo de compromisos · estado al 16-12-2026 "
                     "(main 71615e2) · el detalle completo está en los models.py", tam=13, color="#607D8B")
    c.add('<rect x="20" y="80" width="1040" height="812" rx="10" fill="#F7F9FC" stroke="#D0D7E2" stroke-width="1.2"/>')
    texto(c, 36, 100, "Matriz SGR: metas, registro diario y puntaje", tam=13, peso="bold", color="#34495E")
    c.add('<rect x="1080" y="80" width="530" height="812" rx="10" fill="#FFFAF2" stroke="#EEDDC4" stroke-width="1.2"/>')
    texto(c, 1096, 100, "Compromisos (tubo de gestión, T1 y T2)", tam=13, peso="bold", color="#34495E")

    azul, morado, verde, teal, cafe = "#E3F2FD", "#F3E5F5", "#E8F5E9", "#E0F2F1", "#FFF3E0"
    # Fila 1
    entidad(c, 40, 120, "Delegacion", "delegacionesAPP", ["nombre", "dirección, encargado y contacto", "activo"],
            relleno=cafe)
    entidad(c, 300, 120, "User", "Django", ["username (RUT) y clave con hash", "nombre y correo",
                                            "groups: perfil de acceso", "is_active"], relleno=morado)
    entidad(c, 560, 120, "Cargo", "seguridadAPP", ["nombre", "descripción", "activo"], relleno=morado)
    entidad(c, 820, 120, "Periodo", "sgr_maestrosAPP", ["codigo (ej. 2026-T4)", "fecha_inicio y fecha_fin",
                                                        "cerrado"], relleno=azul)
    # Fila 2
    entidad(c, 40, 300, "Ausencia", "matrizAPP", ["funcionario → User", "delegacion → Delegacion",
                                                  "tipo, fechas y días", "registrado_por → User", "activo"],
            relleno=teal)
    entidad(c, 300, 300, "PerfilUsuario", "seguridadAPP", ["usuario → User (1:1)", "rut",
                                                            "delegacion → Delegacion", "cargo → Cargo",
                                                            "debe_cambiar_password"], relleno=morado)
    entidad(c, 560, 300, "Meta", "sgr_maestrosAPP", ["codigo y nombre", "periodo → Periodo",
                                                     "actividad → CatalogoActividad", "cargo → Cargo",
                                                     "valor_objetivo", "ponderacion (%)"], relleno=azul)
    entidad(c, 820, 300, "DetallePeriodo", "sgr_maestrosAPP", ["periodo → Periodo", "fechas",
                                                               "dias_computables", "activo"], relleno=azul)
    # Fila 3
    entidad(c, 40, 520, "AjusteDesempeno", "matrizAPP", ["tipo: felicitación o reclamo", "funcionario → User",
                                                         "delegacion → Delegacion", "respaldo (archivo)",
                                                         "registrado_por → User"], relleno=teal)
    entidad(c, 300, 520, "RegistroActividad", "actividadesAPP",
            ["funcionario → PerfilUsuario", "actividad → CatalogoActividad", "fecha_actividad y detalle",
             "evidencia (archivo)", "estado_verificacion", "verificado_por → User", "registrado_por → User",
             "estado_tubo"], relleno=verde, nuevos=("registrado_por → User",))
    entidad(c, 560, 520, "AsignacionMeta", "sgr_maestrosAPP", ["meta → Meta", "funcionario → PerfilUsuario",
                                                               "cantidad_exigida", "ponderacion (%)", "activo"],
            relleno=azul)
    entidad(c, 820, 520, "CatalogoActividad", "sgr_maestrosAPP", ["codigo y nombre", "area", "tipo_gestion",
                                                                  "activo"], relleno=azul)
    # Fila 4
    entidad(c, 40, 760, "ConfiguracionMatriz", "matrizAPP", ["bono_felicitacion_pct", "descuento_reclamo_pct",
                                                             "limitar_felicitaciones_al_tope",
                                                             "actualizado_por → User"], relleno=teal)

    # Relaciones de la matriz (la punta llega a la tabla referenciada)
    flecha(c, [(415, 300), (415, 234)])                       # PerfilUsuario → User
    texto(c, 422, 272, "1:1", tam=10.5, peso="bold", color=GRIS)
    flecha(c, [(300, 380), (285, 380), (285, 160), (272, 160)])   # PerfilUsuario → Delegacion
    flecha(c, [(530, 340), (545, 340), (545, 170), (558, 170)])   # PerfilUsuario → Cargo
    flecha(c, [(675, 300), (675, 217)])                       # Meta → Cargo
    flecha(c, [(790, 360), (805, 360), (805, 170), (818, 170)])   # Meta → Periodo
    flecha(c, [(935, 300), (935, 217)])                       # DetallePeriodo → Periodo
    flecha(c, [(790, 410), (810, 410), (810, 580), (818, 580)])   # Meta → CatalogoActividad
    flecha(c, [(675, 520), (675, 448)])                       # AsignacionMeta → Meta
    flecha(c, [(560, 580), (548, 580), (548, 410), (532, 410)])   # AsignacionMeta → PerfilUsuario
    flecha(c, [(415, 520), (415, 431)])                       # RegistroActividad → PerfilUsuario
    flecha(c, [(415, 700), (415, 730), (935, 730), (935, 634)])   # RegistroActividad → CatalogoActividad
    flecha(c, [(155, 300), (155, 217)])                       # Ausencia → Delegacion
    flecha(c, [(40, 600), (28, 600), (28, 190), (38, 190)])   # AjusteDesempeno → Delegacion

    # Compromisos
    entidad(c, 1100, 120, "Servicio", "delegacionesAPP", ["delegacion → Delegacion", "nombre", "activo"],
            relleno=cafe)
    entidad(c, 1360, 120, "Compromiso", "tubo_gestionAPP", ["tarea", "cumplimiento y estado",
                                                            "delegacion → Delegacion", "servicio → Servicio",
                                                            "creado_por → User"], relleno=cafe,
            nuevos=("creado_por → User",))
    entidad(c, 1100, 300, "AsignacionCompromiso", "T1", ["compromiso → Compromiso", "delegacion y servicio",
                                                         "usuario_asignador → User",
                                                         "anulada, motivo y anulado_por"], relleno=cafe)
    entidad(c, 1360, 300, "RegistroAvance", "T2", ["compromiso → Compromiso", "porcentaje_avance",
                                                   "evidencia y observación", "usuario_registro → User",
                                                   "anulado, motivo y anulado_por"], relleno=cafe)
    entidad(c, 1100, 520, "CorreccionHistorial", "tubo_gestionAPP", ["asignacion → AsignacionCompromiso",
                                                                      "avance → RegistroAvance", "usuario → User",
                                                                      "antes y despues (JSON)"], relleno=cafe,
            nueva=True)
    entidad(c, 1360, 520, "AdjuntoAvance", "tubo_gestionAPP", ["registro → RegistroAvance",
                                                               "archivo y nombre_original",
                                                               "tamano y tipo_contenido"], relleno=cafe)
    entidad(c, 1360, 700, "CambioCompromiso", "tubo_gestionAPP", ["compromiso → Compromiso", "usuario → User",
                                                                  "antes y despues (JSON)"], relleno=cafe,
            nueva=True)
    flecha(c, [(1360, 165), (1332, 165)])                     # Compromiso → Servicio
    flecha(c, [(1215, 300), (1215, 268), (1420, 268), (1420, 251)])   # AsignacionCompromiso → Compromiso
    flecha(c, [(1505, 300), (1505, 251)])                     # RegistroAvance → Compromiso
    flecha(c, [(1215, 520), (1215, 414)])                     # CorreccionHistorial → AsignacionCompromiso
    flecha(c, [(1330, 570), (1345, 570), (1345, 380), (1358, 380)])   # CorreccionHistorial → RegistroAvance
    flecha(c, [(1475, 520), (1475, 431)])                     # AdjuntoAvance → RegistroAvance
    flecha(c, [(1590, 740), (1600, 740), (1600, 200), (1592, 200)])   # CambioCompromiso → Compromiso

    flecha(c, [(30, 918), (70, 918)])
    texto(c, 78, 922, "clave foránea: la punta llega a la tabla referenciada (muchos a uno, salvo 1:1)",
          tam=11, color=GRIS)
    c.add(f'<rect x="640" y="908" width="18" height="14" rx="3" fill="#FFFFFF" stroke="{NUEVO_EVA4}" '
          f'stroke-width="2"/>')
    texto(c, 666, 920, "en naranjo: agregado en la EVA 4 (migraciones actividadesAPP 0003 y "
                       "tubo_gestionAPP 0008 a 0010)", tam=11, color=NUEVO_EVA4)
    texto(c, 30, 950, "Las referencias a User de auditoría (registrado_por, verificado_por, creado_por, "
                      "anulado_por, usuario) y las que cruzan de grupo (delegacion de Servicio y Compromiso) se "
                      "muestran como campo y no se dibujan.", tam=11, color="#78909C")
    c.guardar("modelo_datos_nucleo.svg")


if __name__ == "__main__":
    os.makedirs(DESTINO, exist_ok=True)
    despliegue()
    secuencia()
    flujo()
    arquitectura()
    modelo_datos()
