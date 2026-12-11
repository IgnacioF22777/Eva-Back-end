"""
Genera los diagramas SVG de la documentación del SGR (EVA 4).

Uso (desde la raíz del repositorio):
    python docs/diagramas/generar_diagramas.py

Escribe despliegue_aws.svg, secuencia_sgr_movil.svg y
flujo_cambios_despliegue.svg en esta misma carpeta. No usa librerías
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
    texto(c, 30, 64, "Estado verificado en el servidor el 11-12-2026 · rama main en el commit 852a640 "
                     "(integración EVA 4)", tam=13, color="#607D8B")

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
    carpeta(c, 1360, 260, 200, 92, "~/Eva-Back-end", ["repositorio Git (main)", "commit 852a640"])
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
                     "estado al 11-12-2026", tam=13, color="#607D8B")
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


if __name__ == "__main__":
    os.makedirs(DESTINO, exist_ok=True)
    despliegue()
    secuencia()
    flujo()
