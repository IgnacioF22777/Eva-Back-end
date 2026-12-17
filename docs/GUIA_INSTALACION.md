# Guía de instalación del SGR

Guía paso a paso para instalar el Sistema de Gestión de Resultados (SGR) en un
equipo local y en un servidor AWS EC2, actualizarlo, respaldarlo y verificarlo.

Última actualización: 16-12-2026, versión definitiva del cierre de la EVA 4
(Django 5.2.20 desplegado el 16-12-2026, 1.057 pruebas automatizadas,
verificación del servidor del 17-12-2026 y configuración inicial del sistema
en la Parte G).
Versión anterior: 11-12-2026 (versiones verificadas en el servidor, revisión
de seguridad con `check --deploy`, aplicación SGR Móvil, memoria de
intercambio y respaldo automático recomendados).

Documentos relacionados: [plan de mantención y transferencia](PLAN_MANTENCION_Y_TRANSFERENCIA.md)
y [diagramas](diagramas/README.md).

> **Nunca** escribas contraseñas reales en este documento, en el repositorio ni
> en el informe. Donde aparece `<…>` va un valor que defines tú.

| Componente | Versión requerida | Instalada en el servidor (verificado el 17-12-2026) |
|---|---|---|
| Python | 3.13 | 3.13.15 (entorno `venv313`) |
| Django | 5.2 LTS (ver `requirements.txt`) | 5.2.20, desplegada el 16-12-2026 |
| Base de datos | MariaDB 10.5+ o MySQL 8 | MariaDB 10.5.29 |
| Servidor web | Nginx + Gunicorn | Nginx 1.30.4 y Gunicorn 23.0.0 (3 workers) |
| Sistema operativo | Amazon Linux 2023 | Amazon Linux 2023.12 |
| Instancia | t3.micro o superior | t3.micro: 2 vCPU, 1 GiB de RAM y disco de 8 GB (38 % usado) |

---

## Parte A. Instalación local (Windows, Linux o macOS)

### A1. Requisitos

- Git
- Python 3.13 (en Windows marca «Add Python to PATH» al instalar)
- MariaDB 10.5+ o MySQL 8 instalado y en ejecución
  (en Windows sirve MariaDB Community Server o XAMPP)

### A2. Base de datos

Abre la consola de MariaDB/MySQL como administrador y ejecuta:

```sql
CREATE DATABASE evaluacion_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER '<usuario>'@'localhost' IDENTIFIED BY '<clave>';
GRANT ALL PRIVILEGES ON evaluacion_db.* TO '<usuario>'@'localhost';
-- Solo para correr las pruebas (crean y borran test_evaluacion_db):
GRANT ALL PRIVILEGES ON test_evaluacion_db.* TO '<usuario>'@'localhost';
FLUSH PRIVILEGES;
```

### A3. Código y dependencias

```bash
git clone https://github.com/IgnacioF22777/Eva-Back-end.git
cd Eva-Back-end
python -m venv venv
venv\Scripts\activate            # Windows
source venv/bin/activate         # Linux / macOS
pip install -r requirements.txt
```

### A4. Archivo `.env`

Copia la plantilla y completa los valores marcados como «reemplazar»:

```bash
copy .env.example .env           # Windows
cp .env.example .env             # Linux / macOS
```

Como mínimo:

```
SECRET_KEY=<cadena larga y aleatoria>
DB_NAME=evaluacion_db
DB_USER=<usuario>
DB_PASSWORD=<clave>
DB_HOST=127.0.0.1
DB_PORT=3306
DEBUG=True
```

`.env.example` documenta además las variables opcionales con su valor por
defecto: adjuntos (`ADJUNTOS_*`), reglas de la matriz (`SGR_BONO_FELICITACION`,
`SGR_DESCUENTO_RECLAMO`, `SGR_TOPE_CUMPLIMIENTO`) y umbrales de las alertas R6
(`SGR_ALERTA_*`). Si no se definen, se usan esos valores.

- En local va `DEBUG=True`: con `False`, `runserver` no entrega los archivos
  estáticos y la página se ve sin estilos.
- Sin las variables `EMAIL_*`, los correos de recuperación de contraseña se
  muestran en la consola en lugar de enviarse.
- Para generar `SECRET_KEY`:
  `python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"`

### A5. Tablas, roles y primer usuario

```bash
python manage.py migrate
python manage.py crear_roles
python manage.py createsuperuser
```

Sin `createsuperuser` la base no tiene usuarios y nadie puede iniciar sesión.
Con el sistema instalado, la Parte G explica cómo dejarlo listo para los
usuarios (delegaciones, cargos, cuentas, período y metas).

### A6. Datos (opcionales)

```bash
# Delegaciones, servicios y compromisos de ejemplo
python manage.py import_data

# 8 cargos del descriptor y sus metas reales (matriz SGR T3 2026)
python manage.py cargar_cargos_metas --dry-run
python manage.py cargar_cargos_metas

# Registro municipal de juntas de vecinos y organizaciones (2.709)
# La planilla no está en el repositorio: pídela al equipo.
python manage.py importar_organizaciones "ruta/base datos JJVV.xlsx" --dry-run
python manage.py importar_organizaciones "ruta/base datos JJVV.xlsx"
```

Los tres comandos se pueden ejecutar varias veces sin duplicar datos.
`import_data` debe ir **antes** de `importar_organizaciones`, porque las
organizaciones se asocian a las delegaciones.

Datos de demostración (equipos ficticios en Centro y Las Compañías, con
actividades, verificación, tubo, ausencias, felicitaciones, cartas y reportes):

```bash
python manage.py cargar_datos_demo --clave "<clave de las cuentas demo>"
python manage.py cargar_datos_demo --clave "<clave>" --reiniciar   # regenera
```

Requiere haber ejecutado antes `import_data`, `cargar_cargos_metas` y
`createsuperuser`; si falta alguno, el comando lo indica sin crear nada. La
clave se escribe en la consola y no queda en el repositorio.

Datos de demostración de comunidad, metas individuales y regalos
(territorios, vecinos, socios y directiva de una junta de vecinos por
delegación, hitos con responsable, metas asignadas a una funcionaria y una
campaña de Navidad con niños inscritos). Va **después** de
`cargar_datos_demo` e `importar_organizaciones`, porque usa sus
funcionarios y juntas de vecinos. Se puede repetir sin duplicar:

```bash
python manage.py cargar_datos_comunidad
```

Limpieza de registros de prueba (por ejemplo, una delegación «string»
creada desde Swagger o un cargo «prueba»). Hace baja lógica: no borra nada
y todo se puede reactivar desde las pantallas de mantención:

```bash
python manage.py limpiar_datos_prueba --dry-run   # muestra lo que haría
python manage.py limpiar_datos_prueba
```

### A7. Ejecutar y probar

```bash
python manage.py runserver
```

Abre `http://127.0.0.1:8000/seguridad/login/` y entra con el superusuario.

```bash
python manage.py check
python manage.py test                                  # sobre MariaDB (usa el .env)
python manage.py test --settings=config.settings_pruebas   # sin MariaDB ni .env (SQLite en memoria)
```

Resultado esperado al 17-12-2026 en `main` (commit `e596eaf`, con los PR #58
a #60): **1.057 pruebas OK**, 1.036 de Django y 21 de navegador. Cada PR
que agrega pruebas debe actualizar este número.

Las pruebas de navegador (etiqueta `selenium`) abren Chrome o Edge; si no hay
ninguno instalado, se omiten. Para correr cada grupo por separado:

```bash
python manage.py test --settings=config.settings_pruebas --exclude-tag selenium   # 1.036 de Django
python manage.py test --settings=config.settings_pruebas --tag selenium           # 21 de navegador
```

Para elegir el navegador se define `SGR_NAVEGADOR` (`chrome` o `edge`); con
`SGR_SELENIUM_OBLIGATORIO=1` fallan en vez de omitirse si no hay navegador.
En PowerShell: `$env:SGR_NAVEGADOR = "edge"`.

`check` no debe mostrar advertencias `sgr.W001`/`sgr.W002`; si aparecen, las
versiones instaladas no coinciden con `requirements.txt`
(`pip install -r requirements.txt`).

---

## Parte B. Instalación en un servidor AWS EC2

### B1. Instancia

1. Lanza una instancia **Amazon Linux 2023** (t3.micro es suficiente).
2. Grupo de seguridad:
   - SSH (22): solo desde tu IP.
   - HTTP (80): desde cualquier lugar.
   - **No** abras el 3306 (MariaDB) a internet.
3. Asocia una **IP elástica** para que la dirección no cambie al reiniciar.
4. Conéctate:

```bash
ssh -i "ruta/llave.pem" ec2-user@<IP elástica>
```

### B2. Paquetes

```bash
sudo dnf update -y
sudo dnf install -y git nginx mariadb105-server mariadb105-devel \
    python3.13 python3.13-devel gcc mariadb-connector-c-devel
sudo systemctl enable --now mariadb nginx
```

El Python 3.9 del sistema no se toca: lo usa `dnf`. El proyecto usa
`python3.13` en su propio entorno virtual.

**Memoria de intercambio (recomendada en t3.micro).** La instancia tiene
1 GiB de RAM y Amazon Linux no crea *swap*. Durante `pip install`, una carga
alta o una prueba de estrés, el sistema puede terminar procesos («Killed»).
Un archivo de 1 GB lo evita:

```bash
sudo dd if=/dev/zero of=/swapfile bs=1M count=1024
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile swap swap defaults 0 0' | sudo tee -a /etc/fstab
swapon --show                              # debe listar /swapfile
```

> Al 17-12-2026 el servidor **no** tiene memoria de intercambio. Queda
> recomendado en el [plan de mantención](PLAN_MANTENCION_Y_TRANSFERENCIA.md).

### B3. MariaDB

```bash
sudo mariadb-secure-installation
sudo mariadb
```

Dentro de la consola ejecuta el mismo SQL del paso A2. MariaDB queda escuchando
solo en `127.0.0.1`.

### B4. Código, entorno y `.env`

```bash
cd ~
git clone https://github.com/IgnacioF22777/Eva-Back-end.git
cd Eva-Back-end
python3.13 -m venv venv313
venv313/bin/pip install --upgrade pip
venv313/bin/pip install -r requirements.txt
nano .env
```

Contenido del `.env` en el servidor:

```
SECRET_KEY=<cadena larga y aleatoria, distinta de la local>
DB_NAME=evaluacion_db
DB_USER=<usuario>
DB_PASSWORD=<clave>
DB_HOST=127.0.0.1
DB_PORT=3306
DEBUG=False
ALLOWED_HOSTS=<IP elástica>,localhost,127.0.0.1

# Recuperación de contraseña por correo (SMTP)
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=<servidor SMTP>
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=<cuenta>
EMAIL_HOST_PASSWORD=<clave de aplicación>
DEFAULT_FROM_EMAIL=SGR La Serena <cuenta>
```

```bash
chmod 600 .env
```

### B5. Preparar Django

```bash
venv313/bin/python manage.py migrate
venv313/bin/python manage.py collectstatic --noinput
venv313/bin/python manage.py crear_roles
venv313/bin/python manage.py createsuperuser
mkdir -p media && chmod 750 media
venv313/bin/python manage.py check --deploy
```

`migrate` también crea la tabla de caché compartida `sgr_cache`.
Luego carga los datos del paso A6 con `venv313/bin/python`.

`check --deploy` revisa la configuración de seguridad. Con HTTPS activo (B9)
quedan estas advertencias, que se **aceptan** por las razones indicadas:

| Advertencia | Por qué se acepta |
|---|---|
| `security.W008` (`SECURE_SSL_REDIRECT`) | Nginx ya redirige todo el puerto 80 a HTTPS (301). Si se quiere, se activa con `SECURE_SSL_REDIRECT=True` en el `.env`. |
| `security.W005` (HSTS con subdominios) | `sslip.io` es un dominio compartido: no corresponde aplicar HSTS a sus otros subdominios. |
| `security.W021` (HSTS *preload*) | Un dominio compartido no se puede inscribir en la lista de precarga de los navegadores. |

Cualquier otra advertencia se corrige antes de abrir el sitio. En particular,
`security.W009` indica que `SECRET_KEY` es corta o fue generada por Django
como clave de desarrollo (`django-insecure-…`): genera una nueva con el
comando de A4 (50 caracteres aleatorios), ponla en el `.env` y reinicia
Gunicorn. Al cambiarla se cierran todas las sesiones web y dejan de servir
los tokens de la API y los enlaces de recuperación de contraseña emitidos
antes, por lo que conviene hacerlo fuera del horario de uso.

### B6. Gunicorn (servicio)

```bash
sudo nano /etc/systemd/system/gunicorn.service
```

```ini
[Unit]
Description=Gunicorn - SGR
After=network.target mariadb.service

[Service]
User=ec2-user
Group=ec2-user
WorkingDirectory=/home/ec2-user/Eva-Back-end
ExecStart=/home/ec2-user/Eva-Back-end/venv313/bin/gunicorn --workers 3 --bind unix:/home/ec2-user/Eva-Back-end/Eva-Back-end.sock config.wsgi:application
Restart=on-failure
RestartSec=5s

[Install]
WantedBy=multi-user.target
```

Es el mismo servicio que funciona en el servidor (revisado el 11-12-2026 con
`systemctl cat gunicorn`), con una diferencia: aquí `After=` incluye
`mariadb.service`, para que al encender la instancia Gunicorn arranque
después de la base de datos. En el servidor solo dice `After=network.target`
y conviene agregarlo en la próxima mantención. Tres *workers* es lo
recomendado para 2 vCPU; con 1 GiB de RAM no conviene subirlo.

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now gunicorn
systemctl status gunicorn
```

### B7. Nginx

Amazon Linux no trae el archivo `proxy_params` que usa `eva.conf`; créalo:

```bash
sudo tee /etc/nginx/proxy_params > /dev/null <<'EOF'
proxy_set_header Host $http_host;
proxy_set_header X-Real-IP $remote_addr;
proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
proxy_set_header X-Forwarded-Proto $scheme;
EOF
```

`X-Real-IP` es necesario: el límite de solicitudes de recuperación de
contraseña cuenta por IP del cliente.

Copia la configuración del sitio, cambia la IP en `server_name` y valida:

```bash
sudo cp ~/Eva-Back-end/eva.conf /etc/nginx/conf.d/eva.conf
sudo nano /etc/nginx/conf.d/eva.conf      # server_name <IP elástica>;
chmod 711 /home/ec2-user                   # Nginx debe poder llegar al socket y a staticfiles
sudo nginx -t && sudo systemctl reload nginx
```

### B8. Verificación

Antes de activar HTTPS (B9) las direcciones son `http://<IP>/…`; después,
`https://<dominio>/…`. La última columna es el resultado del servidor del
proyecto el 17-12-2026 (`https://44-217-180-71.sslip.io`, commit `71615e2`).

| Comprobación | Resultado esperado | 17-12-2026 |
|---|---|---|
| `/seguridad/login/` | 200, página con estilos | 200 |
| `/admin/` | 404 (Django Admin cerrado) | 404 |
| `/media/` | 404 (archivos subidos no públicos) | 404 |
| `/phpmyadmin/` desde internet | 403 por HTTP y 404 por HTTPS (solo por túnel SSH) | 404 |
| `/api/swagger/` | 200, documentación de la API | 200 |
| `/api/yo/` sin token | 401 | 401 |
| `/alertas/` sin sesión | 302 hacia el login | 302 |
| `http://<dominio>/seguridad/login/` | 301 hacia `https://` | 301 |
| Cabeceras de la respuesta | `Strict-Transport-Security`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin` y cookie `csrftoken` con `Secure` | Todas presentes |
| Iniciar sesión con el superusuario | Panel del Administrador | — |
| 5 contraseñas erróneas seguidas | El 6.º intento responde 429 | — |
| `systemctl is-active nginx gunicorn mariadb` | `active` × 3 | `active` × 3 |
| `manage.py showmigrations --plan \| grep -c "\[ \]"` | 0 (sin migraciones pendientes) | 0 |
| `manage.py check --deploy` | Sin errores; las advertencias se revisan con la tabla de B5 | Sin errores; 3 advertencias, las esperadas en B5 |

### B9. HTTPS con Let's Encrypt

Let's Encrypt entrega certificados para un nombre de dominio, no para una IP
sola. Si el proyecto no tiene dominio propio se usa **sslip.io**, un servicio
DNS gratuito que traduce `44-217-180-71.sslip.io` a `44.217.180.71` sin
registrar nada.

1. En la consola de AWS, en el **Security Group** de la instancia, abrir el
   puerto **443 (HTTPS)** a `0.0.0.0/0` (el 80 debe seguir abierto: Let's
   Encrypt lo usa para validar y Nginx para redirigir).
2. Agregar el nombre en `server_name` de `/etc/nginx/conf.d/eva.conf`:

   ```nginx
   server_name 44.217.180.71 44-217-180-71.sslip.io;
   ```

3. Instalar Certbot y pedir el certificado (Certbot edita `eva.conf`, agrega
   el bloque `listen 443 ssl` y la redirección desde HTTP):

   ```bash
   sudo dnf install -y certbot python3-certbot-nginx
   sudo nginx -t && sudo systemctl reload nginx
   sudo certbot --nginx -d 44-217-180-71.sslip.io --redirect \
        -m <correo del equipo> --agree-tos --no-eff-email
   ```

4. En el `.env` del servidor:

   ```ini
   ALLOWED_HOSTS=44-217-180-71.sslip.io,44.217.180.71,localhost,127.0.0.1
   USE_HTTPS=True
   CSRF_TRUSTED_ORIGINS=https://44-217-180-71.sslip.io
   SECURE_HSTS_SECONDS=3600
   ```

5. `sudo systemctl restart gunicorn`.
6. Renovación automática (el certificado dura 90 días):

   ```bash
   sudo systemctl enable --now certbot-renew.timer
   sudo certbot renew --dry-run
   ```

| Comprobación | Resultado esperado |
|---|---|
| `https://44-217-180-71.sslip.io/seguridad/login/` | 200 con candado |
| `http://44-217-180-71.sslip.io/` | 301 hacia `https://` |
| Iniciar sesión y enviar un formulario | Funciona (sin error 403 de CSRF) |
| Cookies `sessionid` y `csrftoken` en el navegador | Marcadas como *Secure* |

Si algo falla, volver a `USE_HTTPS=False` y reiniciar Gunicorn: el sitio
sigue funcionando por HTTP.

#### Cómo quedó aplicado en el servidor (24-11-2026)

HTTPS se activó siguiendo los pasos anteriores, con estos ajustes para no
dejar el sitio inaccesible en ningún momento:

1. **Respaldo previo** de `/etc/nginx/conf.d/eva.conf` (en `/root/`) y del
   `.env` (en `~/backups/`).
2. **Certificado sin que Certbot edite Nginx**:

   ```bash
   sudo certbot certonly --nginx -d 44-217-180-71.sslip.io \
        --agree-tos --register-unsafely-without-email -n
   ```

   Así el bloque `listen 443 ssl` se escribe a mano en `eva.conf` y el puerto
   80 sigue atendiendo el sitio hasta comprobar que el 443 responde.
3. **Bloque 443** en `eva.conf`: `listen 443 ssl`, `http2 on`, el certificado
   de `/etc/letsencrypt/live/44-217-180-71.sslip.io/`,
   `include /etc/letsencrypt/options-ssl-nginx.conf`, `client_max_body_size
   30M` y las mismas `location /static/` y `location /` del puerto 80.
4. **Comprobación desde fuera** (el Security Group `launch-wizard-1` debe
   tener el 443 abierto). Recién entonces el bloque del puerto 80 se cambia a:

   ```nginx
   location / {
       return 301 https://44-217-180-71.sslip.io$request_uri;
   }
   ```

   Se conserva `location /phpmyadmin` en el puerto 80 para que el túnel SSH
   siga funcionando.
5. **`.env`** con las variables del paso 4 y reinicio de Gunicorn.
6. **Renovación**: `sudo systemctl enable --now certbot-renew.timer` y un
   script que recarga Nginx con el certificado nuevo:

   ```bash
   printf '#!/bin/sh\nsystemctl reload nginx\n' | \
       sudo tee /etc/letsencrypt/renewal-hooks/deploy/recargar-nginx.sh
   sudo chmod 755 /etc/letsencrypt/renewal-hooks/deploy/recargar-nginx.sh
   sudo certbot renew --dry-run
   ```

Resultado verificado: certificado válido hasta el 22-02-2027, HTTP → 301 a
HTTPS, cookies `Secure`, HSTS de 3600 s, login con CSRF sin errores y
renovación simulada correcta.

> En la red del laboratorio, `http://44-217-180-71.sslip.io` (sin la «s»)
> puede aparecer bloqueado por el filtro de la red del instituto; por
> `https://` funciona. Desde fuera del instituto la redirección funciona normal.

---

## Parte C. Actualizar el servidor (despliegue de una versión nueva)

Siempre en este orden: el login falla si Gunicorn arranca con código nuevo
antes de aplicar las migraciones.

```bash
cd ~/Eva-Back-end
# 1. Respaldo
mkdir -p ~/backups && chmod 700 ~/backups
git log --oneline -1 > ~/backups/commit_anterior_$(date +%Y%m%d_%H%M%S).txt   # para volver atrás
mariadb-dump -u <usuario> -p --single-transaction --quick --hex-blob evaluacion_db \
    > ~/backups/evaluacion_db_$(date +%Y%m%d_%H%M%S).sql
chmod 600 ~/backups/*.sql                   # el respaldo tiene datos personales
# 2. Código y dependencias
git pull --ff-only origin main
venv313/bin/pip install -r requirements.txt
#    Si la versión trae variables nuevas, agrégalas al .env (compara con .env.example)
# 3. Base de datos y estáticos
venv313/bin/python manage.py showmigrations --plan | grep "\[ \]"   # qué migraciones se aplicarán
venv313/bin/python manage.py migrate
venv313/bin/python manage.py crear_roles
venv313/bin/python manage.py collectstatic --noinput
venv313/bin/python manage.py check
# 4. Recién ahora reiniciar
sudo systemctl restart gunicorn
```

Luego repite la verificación B8 y, si cambió la API, la verificación de
SGR Móvil (Parte F).

Antes de desplegar, revisa en el PR si trae **migraciones** (carpetas
`migrations/`) o **dependencias** nuevas (`requirements.txt`): en ese caso,
el respaldo del paso 1 es obligatorio y conviene desplegar fuera del horario
de uso.

> El despliegue de la integración EVA 4 (08-12-2026) usó un respaldo
> completo en `~/respaldos_sgr/<fecha>/`: base (`.sql.gz`), código, `media/`,
> `.env` y el commit anterior, con sumas `SHA256SUMS`. Cualquiera de las dos
> carpetas sirve; lo importante es que el respaldo exista **antes** de
> `migrate` y que solo lo pueda leer `ec2-user` (permisos 700 y 600).

### Volver atrás

```bash
git log --oneline -5                      # elegir el commit anterior
git checkout <commit>                     # o revertir el merge en GitHub
mariadb -u <usuario> -p evaluacion_db < ~/backups/<respaldo>.sql   # solo si las migraciones dañaron datos
sudo systemctl restart gunicorn
```

---

## Parte D. Respaldo y restauración

```bash
# Respaldo
mariadb-dump -u <usuario> -p --single-transaction --quick --hex-blob evaluacion_db \
    > ~/backups/evaluacion_db_$(date +%Y%m%d_%H%M%S).sql
# Comprobar que el respaldo está completo
tail -1 ~/backups/<respaldo>.sql          # debe decir «Dump completed»
# Restaurar en una base de prueba (nunca directo sobre producción)
sudo mariadb -e "CREATE DATABASE restauracion_prueba"
mariadb -u <usuario> -p restauracion_prueba < ~/backups/<respaldo>.sql
```

Respalda también la carpeta `media/` (evidencias subidas):
`tar czf ~/backups/media_$(date +%Y%m%d).tar.gz media/`.

### D2. Respaldo automático diario (recomendado)

Al 16-12-2026 los respaldos se hacen a mano antes de cada despliegue. Para
no perder más de un día de datos, se recomienda programar uno diario con
`systemd` (Amazon Linux 2023 no trae `cron`).

1. Credenciales de MariaDB para el respaldo, legibles solo por `ec2-user`
   (se escriben con el editor para que la clave no quede en el historial de
   la consola):

   ```bash
   nano ~/.my.cnf
   #   [client]
   #   user=<usuario>
   #   password=<clave>
   chmod 600 ~/.my.cnf
   ```

2. Script `~/respaldo_diario.sh`:

   ```bash
   #!/bin/bash
   set -euo pipefail
   DESTINO=/home/ec2-user/backups
   FECHA=$(date +%Y%m%d_%H%M%S)
   umask 077
   mkdir -p "$DESTINO"
   mariadb-dump --single-transaction --quick --hex-blob evaluacion_db \
       | gzip > "$DESTINO/diario_evaluacion_db_$FECHA.sql.gz"
   tar czf "$DESTINO/diario_media_$FECHA.tar.gz" -C /home/ec2-user/Eva-Back-end media
   # Conserva 14 días de respaldos diarios
   find "$DESTINO" -name 'diario_*' -mtime +14 -delete
   ```

   ```bash
   chmod 700 ~/respaldo_diario.sh
   ```

3. Servicio y temporizador:

   ```bash
   sudo tee /etc/systemd/system/sgr-respaldo.service > /dev/null <<'EOF'
   [Unit]
   Description=Respaldo diario del SGR
   After=mariadb.service

   [Service]
   Type=oneshot
   User=ec2-user
   ExecStart=/home/ec2-user/respaldo_diario.sh
   EOF

   sudo tee /etc/systemd/system/sgr-respaldo.timer > /dev/null <<'EOF'
   [Unit]
   Description=Respaldo diario del SGR (03:30 hora de Chile)

   [Timer]
   OnCalendar=*-*-* 03:30:00 America/Santiago
   Persistent=true

   [Install]
   WantedBy=timers.target
   EOF

   sudo systemctl daemon-reload
   sudo systemctl enable --now sgr-respaldo.timer
   sudo systemctl start sgr-respaldo.service      # primera ejecución de prueba
   systemctl list-timers sgr-respaldo.timer
   ls -l ~/backups | tail -3
   ```

   `Persistent=true` hace que, si la instancia estaba apagada a esa hora (el
   laboratorio de AWS se apaga solo), el respaldo se haga al encenderla.

4. **Copia fuera del servidor.** Los respaldos guardados en la misma
   instancia se pierden si se pierde la instancia. Al menos una vez por
   semana, descarga el último a un equipo del equipo (o a un *bucket* S3
   privado):

   ```bash
   scp -i "ruta/llave.pem" "ec2-user@<IP>:backups/diario_evaluacion_db_*.sql.gz" ./respaldos/
   ```

   Guarda esas copias en una carpeta cifrada o de acceso restringido: tienen
   RUT, nombres y teléfonos de vecinos y funcionarios.

---

## Parte E. Cierre: cambio de contraseñas

Al terminar la evaluación, cambia **todas** las credenciales que se usaron
durante la revisión:

1. Usuarios del SGR (superusuario y cuentas de demostración): desde
   Seguridad → Usuarios → «Restablecer contraseña».
2. Usuario de MariaDB:
   `ALTER USER '<usuario>'@'localhost' IDENTIFIED BY '<clave nueva>';`
   y actualiza `DB_PASSWORD` en el `.env`.
3. `SECRET_KEY` nueva en el `.env`, generada con el comando de A4 (cierra
   todas las sesiones abiertas e invalida los tokens de SGR Móvil).
4. Clave de aplicación del correo, si se compartió.
5. Llave SSH (`.pem`) de la instancia, si se compartió fuera del equipo: crea
   un par nuevo en EC2, agrégalo a `~/.ssh/authorized_keys`, comprueba que
   entra y recién entonces quita la llave antigua.
6. `sudo systemctl restart gunicorn` y repite la verificación B8.
   `check --deploy` no debe mostrar `security.W009`.

---

## Parte F. Aplicación SGR Móvil (Android)

SGR Móvil es la aplicación Android del proyecto. Su código está fuera de
este repositorio; aquí se documenta lo que el **servidor** necesita para que
funcione y cómo comprobarlo. La aplicación no guarda contraseñas: inicia
sesión con la API, usa tokens JWT y, para mostrar las pantallas web, pide
una sesión con `/api/sesion-web/`. El diagrama de secuencia está en
[`diagramas/secuencia_sgr_movil.svg`](diagramas/secuencia_sgr_movil.svg).

### F1. Requisitos del servidor

- HTTPS activo (B9). La aplicación debe apuntar a
  `https://44-217-180-71.sslip.io/api/` (o al dominio que lo reemplace) y no
  a `http://`.
- Si cambia el dominio, actualizar `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS`
  en el `.env` y la dirección configurada en la aplicación.
- Duración de los tokens (`config/settings.py`, `SIMPLE_JWT`): acceso
  30 minutos y renovación 8 horas, igual que la sesión web. Al cambiar la
  contraseña o desactivar la cuenta, los tokens dejan de servir.

| Ruta | Uso en la aplicación |
|---|---|
| `POST /api/token/` | Inicio de sesión con RUT o correo y contraseña. Comparte el bloqueo de la web: 5 intentos fallidos bloquean 15 minutos (429). |
| `POST /api/token/refresh/` | Renueva el token de acceso con el de renovación. |
| `GET /api/yo/` | Datos y perfil del usuario conectado. |
| `POST /api/sesion-web/` | Con el token de acceso, crea la sesión web (cookies `sessionid` y `csrftoken`) que vence junto con el token. Responde 204; 401 si el token no es válido y 403 si la cuenta no tiene perfil. |
| `GET /api/adjuntos/<id>/descargar/` | Descarga una evidencia de un avance, con los mismos permisos y ámbito por delegación de la web. |

### F2. Verificación después de un despliegue

Con una cuenta de prueba (no la del Administrador), desde un equipo con
`curl`. Escribe la contraseña en el archivo `cuerpo.json` con un editor, no en
la consola, y bórralo al terminar:

```bash
# cuerpo.json: {"username": "<rut de prueba>", "password": "<clave de prueba>"}
curl -s -X POST https://<dominio>/api/token/ \
     -H "Content-Type: application/json" -d @cuerpo.json      # 200 con access y refresh
curl -s https://<dominio>/api/yo/ -H "Authorization: Bearer <access>"    # 200 con el perfil
curl -s -o /dev/null -w "%{http_code}\n" -X POST https://<dominio>/api/sesion-web/ \
     -H "Authorization: Bearer <access>"                       # 204
curl -s -o /dev/null -w "%{http_code}\n" -X POST https://<dominio>/api/sesion-web/   # 401 sin token
rm cuerpo.json
```

En el teléfono: iniciar sesión, abrir una pantalla web desde la aplicación
(debe entrar sin pedir la contraseña otra vez) y descargar una evidencia de
un avance de la propia delegación.

---

## Parte G. Configuración inicial del SGR (primer uso)

Con el sistema instalado (A5 o B5) y antes de que entren los usuarios, una
cuenta con perfil Administrador lo configura desde la interfaz web. El orden
importa: cada paso usa lo que se creó en el anterior. El uso diario de cada
perfil está en el manual de usuario.

| Paso | Menú | Qué se hace |
|---|---|---|
| 1. Delegaciones y servicios | General › Delegaciones › «+ Nueva delegación» | Crear las delegaciones y sus servicios. Con `import_data` (A6) se cargan las de ejemplo. |
| 2. Cargos | Seguridad › Cargos › «+ Nuevo Cargo» | Crear los cargos del descriptor. Con `cargar_cargos_metas` (A6) se cargan los 8 cargos y sus metas del T3 2026. |
| 3. Usuarios | Seguridad › Usuarios › «+ Nuevo Usuario» | Crear cada cuenta con su RUT, perfil (Administrador, Coordinador o Funcionario), delegación y cargo. La primera vez, el usuario debe cambiar la contraseña temporal. |
| 4. Catálogo de actividades | Gestión SGR › Catálogo de Actividades › «+ Nueva Actividad» | Código, nombre, área y tipo de gestión de cada actividad que se registra. |
| 5. Período | Gestión SGR › Gestión de Períodos › «+ Nuevo Período» | Código (por ejemplo `2027-T1`), nombre y fechas. Los períodos no pueden cruzarse. No marcar «Período cerrado»: un período cerrado ya no se edita. |
| 6. Días computables | Gestión SGR › Detalle de Período › «+ Nuevo Detalle» | Tramos del período con sus días computables (feriados y días sin atención). |
| 7. Metas por cargo | Gestión SGR › Gestión de Metas › «+ Nueva Meta» | Período, cargo, actividad del catálogo, valor objetivo y ponderación. Las metas de un cargo no pueden pasar del 100 % en el período. |
| 8. Metas por funcionario (opcional) | Gestión SGR › Metas por Funcionario › «+ Asignar meta» | Cantidad exigida y ponderación propias de una persona. Reemplazan las de su cargo solo para ella; sin asignación, usa la meta del cargo. Sus metas del trimestre tampoco pueden pasar del 100 %. |
| 9. Reglas de la matriz | Matriz SGR › Configuración de porcentajes | Bono por felicitación, descuento por reclamo y si las felicitaciones respetan el tope. |
| 10. Comprobar | Actividades › Dashboard de la delegación | Con las primeras actividades aprobadas aparecen el avance, el cumplimiento por funcionario (semáforo) y los pendientes de verificar. |

Al terminar el trimestre: revisar los cálculos (plan de mantención,
sección 5) y cerrar el período desde Gestión de Períodos. El cierre no se
puede deshacer.

---

## Problemas comunes

| Síntoma | Causa y solución |
|---|---|
| `Can't connect to server on '127.0.0.1'` | MariaDB/MySQL no está instalado o encendido (A1, B2). |
| Página sin estilos en local | `DEBUG=False` en el `.env` local: usa `DEBUG=True`. |
| Página sin estilos en el servidor | Falta `collectstatic` o Nginx no puede leer `staticfiles` (`chmod 711 /home/ec2-user`). |
| `400 Bad Request` | La IP o el dominio no está en `ALLOWED_HOSTS` del `.env`. |
| `502 Bad Gateway` | Gunicorn detenido: `sudo journalctl -u gunicorn -n 50`. |
| `413 Request Entity Too Large` | Falta `client_max_body_size 30M` en `eva.conf`. |
| Advertencia `sgr.W002` | Versiones distintas a `requirements.txt`: reinstala dependencias. |
| `pip` no encuentra una versión | Se está usando un Python distinto de 3.13. |
| SSH con *timeout* | La instancia está apagada o tu IP no está permitida en el grupo de seguridad. |
| `Killed` durante `pip install` o el sitio se cae con carga alta | Falta memoria: crea la memoria de intercambio (B2). Revisa con `sudo dmesg \| grep -i "out of memory"`. |
| SGR Móvil responde «sesión expirada» o 401 | El token de acceso dura 30 minutos: la aplicación debe renovarlo con `/api/token/refresh/`. Si se cambió la contraseña o la `SECRET_KEY`, hay que iniciar sesión de nuevo. |
| `/api/sesion-web/` responde 403 | La cuenta no tiene perfil (Administrador, Coordinador o Funcionario) o está desactivada. |
| La instancia no responde después de encenderla | El laboratorio de AWS la apaga solo: enciéndela desde la consola. La IP elástica no cambia; espera 1 o 2 minutos a que arranquen los servicios. |
| Advertencia `security.W009` en `check --deploy` | `SECRET_KEY` débil o de desarrollo: genera una nueva (B5 y Parte E). |

---

## Registro de pruebas de esta guía

La guía debe probarla una persona distinta de quien la escribió.

| Parte | Probada por | Fecha | Resultado / observaciones |
|---|---|---|---|
| A. Local | Ignacio Figueroa (caso CM-007, siguiendo la guía al pie de la letra) | 26-11-2026 | Aprobada en Linux (EC2, carpeta, entorno y base nuevos): `pip install`, `migrate`, `crear_roles`, `createsuperuser`, datos de ejemplo y demo, `check` sin advertencias, ingreso con el superusuario y 818 pruebas OK en 34 s. Incidencia: esta sección decía 691 pruebas (DEF-19, corregido). `importar_organizaciones` no se ejecutó porque la planilla no está en el repositorio. Pendiente: que la pruebe una persona distinta del autor y en Windows. |
| B. Servidor nuevo | | | |
| A7. Pruebas automatizadas | Ignacio Figueroa | 17-12-2026 | Aprobada en `main` `e596eaf` (PR #58 a #60): 1.036 pruebas de Django y 21 de navegador en Chrome, todas OK. |
| A7. Pruebas automatizadas | Ignacio Figueroa | 16-12-2026 | Aprobada en `main` `71615e2` con Django 5.2.20: 1.021 pruebas de Django en 44 s y 21 de navegador en Chrome en 55 s, todas OK. |
| B8. Verificación del servidor en uso | Ignacio Figueroa | 17-12-2026 | Aprobada después del despliegue de `71615e2` (Django 5.2.20), desde fuera de AWS y por SSH en modo lectura: todas las comprobaciones de la tabla de B8 con el resultado esperado, servicios activos, 0 migraciones pendientes y `check --deploy` sin errores. El 16-12-2026, antes del despliegue (`ff3ab86`), también se aprobó, con el certificado vigente por 67 días. Sigue sin memoria de intercambio. |
| B8. Verificación del servidor en uso | Ignacio Figueroa | 11-12-2026 | Aprobada desde fuera de AWS y por SSH en modo lectura: login 200, `/admin/` y `/media/` 404, `/phpmyadmin/` no accesible, Swagger 200, `/api/yo/` sin token 401, HTTP → 301 a HTTPS, cabeceras de seguridad presentes, servicios activos, 0 migraciones pendientes (commit `852a640`) y certificado vigente hasta el 22-02-2027. Observaciones para el plan de mantención: sin memoria de intercambio y sin respaldo automático. |
| C. Actualización | Ignacio Figueroa | 25-11-2026 | Despliegue del commit `1a9b883` (PR #30) con respaldo previo `evaluacion_db_pre_pr30_20261125_130201.sql`. |
| D. Respaldo y restauración | Ignacio Figueroa (caso CM-008) | 26-11-2026 | Aprobada: «Dump completed», restauración sin errores en `restauracion_prueba`, 44 tablas y 4.319 registros idénticos a la base original; base de prueba eliminada. |
| G. Configuración inicial | Ignacio Figueroa | 16-12-2026 | Pasos 5, 7, 8 y 10 recorridos en una copia local con datos de prueba: período `2027-T1`, meta de un cargo, asignación a una funcionaria y dashboard, con sus mensajes de confirmación. Los registros de prueba se borraron después. |
