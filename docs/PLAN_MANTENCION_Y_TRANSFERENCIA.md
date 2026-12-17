# Plan de mantención y transferencia del SGR

Sistema de Gestión de Resultados (SGR), Municipalidad de La Serena.

| | |
|---|---|
| Versión | 1.1, 16-12-2026 (la 1.0 es del 11-12-2026) |
| Elaboró | Ignacio Figueroa (calidad del software y documentación técnica) |
| Revisa | José Ignacio Villalobos (líder técnico y administrador de AWS) |
| Estado del sistema | `main` en el commit `e596eaf` (cierre de la EVA 4, con los PR #58 a #60 del 17-12-2026). En el servidor está `71615e2`, desplegado el 16-12-2026; `e596eaf` queda para el próximo despliegue. |

Documentos relacionados: [guía de instalación](GUIA_INSTALACION.md),
[diagramas](diagramas/README.md), [demostración y limpieza](DEMOSTRACION_Y_LIMPIEZA.md),
[`README.md`](../README.md) y [`SECURITY.md`](../SECURITY.md).

Dónde está cada aspecto del plan:

| Aspecto | Sección |
|---|---|
| Responsables | 3 (roles y matriz de responsabilidades) y la columna «Responsable» de la 5 |
| Frecuencias | 5 (calendario de mantención preventiva) |
| Recursos | 15 (personas, infraestructura y costo) |
| Herramientas | 16 |
| Continuidad | 8 (respaldos y recuperación) y 17 (continuidad operacional) |
| Soporte | 4 (prioridades) y 18 (niveles, canales y tiempos) |
| Transferencia | 12 |

> Este documento no contiene contraseñas, llaves ni otros secretos. Donde se
> mencionan, se indica dónde están y quién los custodia, nunca su valor.

---

## 1. Objetivo y alcance

Este plan define **cómo se mantiene el SGR en funcionamiento** (qué tareas,
cada cuánto, quién y con qué evidencia) y **cómo se entrega** a quien lo
opere después del proyecto: el área de informática municipal u otro equipo.

Cubre:

- La aplicación web Django y su API REST (`apiAPP`).
- El servidor AWS EC2, con Nginx, Gunicorn y MariaDB.
- La base de datos, las evidencias subidas (`media/`) y los respaldos.
- La parte de servidor de la aplicación **SGR Móvil** (Android). El código de
  la aplicación está en otro repositorio; su entrega se incluye en la
  sección 12.

---

## 2. Inventario del sistema

Datos verificados en el servidor el 11-12-2026 y revisados de nuevo el
16-12-2026 (SSH en modo lectura y `dnf supportinfo`). La arquitectura está en
los [diagramas](diagramas/README.md): despliegue en AWS, arquitectura lógica
por capas y modelo de datos principal.

| Componente | Versión o detalle | Ubicación | Soporte hasta |
|---|---|---|---|
| Código fuente | Django 5.2 LTS, 16 aplicaciones | GitHub `IgnacioF22777/Eva-Back-end` (público), rama `main` | — |
| Integración continua | GitHub Actions «Pruebas»: `check`, migraciones faltantes y batería completa | `.github/workflows/pruebas.yml` | — |
| Servidor | EC2 t3.micro (2 vCPU, 1 GiB, disco de 8 GB), `us-east-1d` | Instancia `i-0f23821287dc77046`, IP elástica `44.217.180.71`, grupo de seguridad `launch-wizard-1` | — |
| Sistema operativo | Amazon Linux 2023.12 | — | 30-06-2029 |
| Servidor web | Nginx 1.30.4 (HTTP → HTTPS, HTTP/2) | `/etc/nginx/conf.d/eva.conf` | 30-06-2029 |
| Servidor de aplicación | Gunicorn 23.0.0, 3 *workers*, servicio `systemd` | `/etc/systemd/system/gunicorn.service` | — |
| Lenguaje | Python 3.13.15 | `~/Eva-Back-end/venv313` | 30-06-2029 (paquete de Amazon Linux) |
| Framework | Django 5.2.20 LTS (PR #56, desplegado el 16-12-2026) | `requirements.txt` | Abril de 2028 |
| Base de datos | MariaDB 10.5.29, solo en `127.0.0.1:3306`, base `evaluacion_db` | Servidor | **Sin soporte desde el 24-06-2025** (ver sección 7) |
| Certificado HTTPS | Let's Encrypt para `44-217-180-71.sslip.io` | `/etc/letsencrypt/` | Vence el 22-02-2027; se renueva solo (`certbot-renew.timer`) |
| Evidencias | Archivos de avances y actividades | `~/Eva-Back-end/media/` | — |
| Configuración y secretos | `.env` con permisos 600 | `~/Eva-Back-end/.env` (no está en el repositorio) | — |
| Respaldos | Manuales antes de cada despliegue | `~/backups/` y `~/respaldos_sgr/<fecha>/` | — |
| Administración de la base | phpMyAdmin (PHP-FPM), solo por túnel SSH | `/var/www/phpmyadmin/` | — |
| Dominio | `sslip.io`, servicio DNS gratuito de terceros | — | Sin compromiso de servicio |
| Aplicación móvil | SGR Móvil (Android), usa `/api/` con JWT | Repositorio aparte, a cargo del líder técnico | — |

---

## 3. Roles y responsabilidades

| Rol | Durante el proyecto (EVA 4) | Responsabilidades |
|---|---|---|
| Líder técnico y administrador de AWS | José Ignacio Villalobos | Aprueba y fusiona los PR, despliega, administra la cuenta de AWS y la llave SSH, mantiene SGR Móvil. |
| Calidad y documentación | Ignacio Figueroa | Pruebas (unitarias, integración, API, estrés), revisión de PR, manuales, este plan y el registro de mantenciones. |
| Seguridad | Camilo Villalobos | Permisos por perfil, pruebas OWASP y Selenium, revisión de dependencias. |
| Infraestructura y documentación final | Orlando Iribarren | Informe final y manuales, revisión integral de pantallas por perfil e integración de los PR de la EVA 4. |
| Contraparte municipal | Municipalidad de La Serena | Dueña de las reglas de negocio (matriz, ponderaciones, feriados). Aprueba los cambios funcionales y recibe el sistema. |
| Administrador del SGR | Usuario con perfil Administrador | Usuarios, períodos, metas, configuración de la matriz y cierre de períodos, desde la interfaz web. |

Después de la transferencia, cada rol técnico debe tener **un titular y un
suplente** con nombre, registrados en el acta de entrega (sección 12.5).

### Matriz de responsabilidades

**R**: lo hace. **A**: aprueba y responde por el resultado (uno por fila).
**C**: se le consulta antes. **I**: se le informa después.

| Actividad | Líder técnico | Calidad | Seguridad | Infraestructura | Contraparte | Administrador del SGR |
|---|---|---|---|---|---|---|
| Revisar y aprobar un PR | A | R | R | C | — | — |
| Desplegar y volver atrás | A, R | C | I | C | I | I |
| Respaldo diario y copia fuera del servidor | A, R | C | — | C | — | — |
| Prueba mensual de restauración | A | R | — | C | — | — |
| Actualizaciones de seguridad (sistema y dependencias) | A | C | R | C | — | — |
| Incidente crítico | A, R | R | R | C | I | I |
| Cambio en una regla de negocio | C | R | — | — | A | C |
| Cuentas de usuario y perfiles | I | — | C | — | I | A, R |
| Cierre de período y revisión de cálculos | I | R | — | — | A | R |
| Documentación y registro de mantenciones | C | A, R | C | R | I | — |

---

## 4. Tipos de mantención

| Tipo | Qué es | Ejemplos en el SGR |
|---|---|---|
| Correctiva | Corregir un error que afecta el uso. | Períodos con fechas cruzadas (corregido en el PR #49), errores 500 encontrados en la revisión por perfil. |
| Preventiva | Evitar fallas antes de que ocurran. | Respaldos, actualizaciones de seguridad, renovación del certificado, revisión de registros, prueba de restauración. |
| Adaptativa | Ajustar el sistema a cambios del entorno. | Migrar MariaDB 10.5 a 11.4, Django 5.2 a 6.2 LTS, cambio de dominio, feriados que la ley traslada de día. |
| Perfectiva | Mejorar a pedido de los usuarios. | Objetivo del semáforo con ausencias, mostrar «Ausente todo el período», mostrar 0,80 como 80 %. |

### Prioridades y tiempos de respuesta

| Prioridad | Cuándo | Respuesta |
|---|---|---|
| Crítica | Sitio caído, pérdida o exposición de datos, falla de seguridad. | El mismo día. Se puede volver atrás antes de corregir (guía, Parte C). |
| Alta | Una función principal no sirve o un cálculo de la matriz da un resultado errado. | 2 días hábiles. |
| Media | Error con alternativa de uso. | En la próxima versión. |
| Baja | Detalle visual o mejora. | Se registra y se prioriza con la contraparte. |

---

## 5. Calendario de mantención preventiva

Cada tarea deja evidencia en el registro de la sección 14.

| Frecuencia | Tarea | Cómo | Responsable |
|---|---|---|---|
| Cada despliegue | Respaldo previo, despliegue ordenado y verificación | Guía, Partes C, B8 y F2 | Líder técnico |
| Diaria (automática) | Respaldo de la base y de `media/` | Guía, Parte D2 (recomendado; aún no está activo) | Servidor |
| Semanal | Copia del último respaldo fuera del servidor | `scp` (guía, D2, paso 4) | Líder técnico |
| Semanal | Servicios y espacio en disco | `systemctl --failed`, `df -h /`, `free -m` | Calidad |
| Semanal | Errores del sistema | `sudo journalctl -u gunicorn -p err --since "7 days ago"` y `sudo tail -50 /var/log/nginx/error.log` | Calidad |
| Mensual | Actualizaciones de seguridad del sistema operativo | `sudo dnf check-update --security`; aplicar con `sudo dnf upgrade --security`, con respaldo previo y fuera del horario de uso. Si se actualiza el *kernel*, reiniciar la instancia. | Líder técnico |
| Mensual | Dependencias de Python | `venv313/bin/pip list --outdated` y avisos de seguridad de GitHub. Cada cambio de versión pasa por un PR con la batería completa. | Seguridad |
| Mensual | Revisión de seguridad de Django | `venv313/bin/python manage.py check --deploy`: solo deben aparecer W005, W008 y W021 (guía, B5). | Seguridad |
| Mensual | Prueba de restauración del respaldo | Guía, Parte D (base de prueba y conteo de tablas y registros) | Calidad |
| Mensual | Certificado HTTPS | `sudo certbot certificates` (más de 30 días de vigencia) | Líder técnico |
| Mensual | Cuentas de usuario | Desactivar a quienes dejaron la municipalidad; revisar quién tiene perfil Administrador. | Administrador del SGR |
| Trimestral (cierre de cada período) | Cálculos de la matriz y feriados | Batería de cálculos (`puntajeEquipoAPP`), revisión de los feriados trasladables del trimestre siguiente y cierre del período. | Calidad y Administrador del SGR |
| Trimestral | Limpieza de datos de prueba | `python manage.py limpiar_datos_prueba --dry-run` | Calidad |
| Semestral | Rotación de credenciales | Guía, Parte E | Líder técnico |
| Anual | Simulacro de recuperación completa | Instalar en una instancia nueva con la guía (Parte B) y restaurar el último respaldo. | Calidad |
| Anual | Fin de soporte de los componentes | Revisar la tabla de la sección 7 y planificar las migraciones. | Líder técnico |

---

## 6. Gestión de cambios

Todo cambio, por pequeño que sea, sigue el mismo camino (diagrama:
[`diagramas/flujo_cambios_despliegue.svg`](diagramas/flujo_cambios_despliegue.svg)):

1. **Solicitud** registrada como *issue* en GitHub, con su prioridad (sección 4).
   Los cambios de reglas de negocio llevan el visto bueno de la contraparte.
2. **Rama** desde `main` con prefijo según el tipo: `fix/`, `feat/`, `docs/` o `test/`.
3. **Cambio con su prueba**: cada corrección agrega la prueba que la habría
   detectado. Una regla de cálculo nueva se valida con un escenario de
   resultado conocido, como en `puntajeEquipoAPP/test_escenarios_calculo.py`.
4. **Pull Request** que declara si trae migraciones, dependencias o variables
   nuevas en el `.env`.
5. **GitHub Actions en verde**: `check`, sin migraciones faltantes y batería completa.
6. **Revisión por otra persona**, nunca por quien hizo el cambio. Si hay
   migraciones, se aplican y se revierten sobre una copia con datos antes de
   aprobar.
7. **Fusión** a `main` por el líder técnico.
8. **Despliegue** según la guía, Parte C (respaldo primero), fuera del horario
   de uso si hay migraciones.
9. **Verificación y registro**: guía B8 y F2, y una fila en la sección 14.

Recomendación: marcar cada versión desplegada con una etiqueta de Git para
saber siempre qué está en el servidor y volver atrás rápido:

```bash
git tag -a despliegue-2026-12-16 71615e2 -m "Cierre EVA 4: Django 5.2.20 (PR #55 y #56)"
git push origin despliegue-2026-12-16
```

---

## 7. Ciclo de vida de los componentes

Fechas consultadas el 11-12-2026 (revisadas el 16-12-2026) con `dnf supportinfo` en el servidor y en
[djangoproject.com](https://www.djangoproject.com/download/).

| Componente | Versión actual | Fin de soporte | Acción | Cuándo |
|---|---|---|---|---|
| MariaDB | 10.5.29 | **Vencido (24-06-2025)**: ya no recibe parches de seguridad | Migrar a MariaDB 11.4 (paquete `mariadb114-server`, soporte hasta el 29-05-2029) | Antes de la transferencia |
| Django | 5.2.20 LTS | Abril de 2028 | Migrar a Django 6.2 LTS (sale en abril de 2027, soporte hasta abril de 2030). Las versiones nuevas de Django no aceptan MariaDB 10.5, por lo que la migración de MariaDB va primero. | Segundo semestre de 2027 |
| Amazon Linux 2023 | 2023.12 | 30-06-2029 | Migrar a la versión siguiente de Amazon Linux en una instancia nueva (guía, Parte B). | 2028 |
| Python | 3.13.15 | 30-06-2029 (paquete de Amazon Linux) | Se actualiza junto con el sistema operativo. | 2028 |
| Nginx | 1.30.4 | 30-06-2029 | Se actualiza con `dnf`. | Mensual |
| Certificado HTTPS | Let's Encrypt | 90 días, renovación automática | Revisar cada mes que la renovación funcione. | Mensual |
| Dependencias de Python | Versiones fijas en `requirements.txt` | Variable | Revisión mensual (sección 5). | Mensual |

### Migración de MariaDB 10.5 a 11.4 (propuesta)

Primero se prueba en una copia; nunca directo en el servidor en uso:

1. En una instancia de prueba (o en un equipo local) con MariaDB 11.4,
   restaurar el último respaldo y ejecutar la batería **sobre MariaDB**:
   `python manage.py test`, no la versión con SQLite.
2. Recorrer los tres perfiles en esa copia (registro, verificación, matriz,
   equipo, exportaciones a Excel y PDF).
3. En el servidor, en una ventana sin uso: respaldo completo; detener
   Gunicorn; reemplazar los paquetes `mariadb105-*` por `mariadb114-*`;
   ejecutar `mariadb-upgrade`; iniciar MariaDB y Gunicorn; repetir la
   verificación B8.
4. Si algo falla: reinstalar `mariadb105-server` y restaurar el respaldo del
   paso 3.

---

## 8. Respaldos y recuperación

| | Hoy (17-12-2026) | Objetivo |
|---|---|---|
| Frecuencia | Manual, antes de cada despliegue | Diaria y automática (guía, D2), más el respaldo de cada despliegue |
| Contenido | Base de datos (y en el despliegue del 08-12-2026, también código, `media/`, `.env` y el commit anterior) | Base de datos y `media/` a diario; `.env`, `eva.conf` y `gunicorn.service` en cada cambio de configuración |
| Ubicación | Solo en la misma instancia | En la instancia y una copia semanal fuera de AWS (o en un *bucket* S3 privado) |
| Conservación | Sin regla | 14 días de respaldos diarios y uno por mes durante un año |
| Permisos | Sin regla | Carpetas 700 y archivos 600 (contienen datos personales) |
| Prueba de restauración | Probada una vez (caso CM-008, 26-11-2026) | Una vez al mes |

**Pérdida máxima aceptada (RPO):** 24 horas de datos.
**Tiempo máximo de recuperación (RTO):** 2 horas en la misma instancia
(restaurar el respaldo, guía Parte D) y 4 horas en una instancia nueva (guía
Parte B más la restauración).

Los secretos (`.env`) no se guardan en el repositorio ni junto a las copias
que salen del servidor: van en el gestor de contraseñas del equipo.

---

## 9. Monitoreo y respuesta a incidentes

Revisión rápida del estado (un solo comando, por SSH):

```bash
systemctl is-active nginx gunicorn mariadb; df -h / | tail -1; free -m | sed -n 2p; \
curl -s -o /dev/null -w "login %{http_code}\n" https://44-217-180-71.sslip.io/seguridad/login/
```

Resultado normal: `active` tres veces, disco bajo 80 %, y `login 200`.

| Síntoma | Diagnóstico | Acción inmediata |
|---|---|---|
| El sitio no carga (sin respuesta) | ¿La instancia está apagada? El laboratorio de AWS la detiene al terminar la sesión. | Encenderla desde la consola de AWS; la IP elástica no cambia. |
| `502 Bad Gateway` | Gunicorn detenido: `sudo systemctl status gunicorn` y `sudo journalctl -u gunicorn -n 50` | `sudo systemctl restart gunicorn`. Si falla por el código nuevo, volver atrás (guía, Parte C). |
| `500` en una pantalla | Error de programación: revisar `journalctl` y reproducirlo en local. | Corrección por PR con prioridad alta o crítica. |
| Error de conexión a la base | `sudo systemctl status mariadb` y `df -h` (un disco lleno detiene MariaDB). | Liberar espacio e iniciar MariaDB. |
| Disco lleno | `du -sh ~/backups /var/log` | Bajar respaldos antiguos a otro equipo y `sudo journalctl --vacuum-size=100M`. |
| Lentitud o procesos terminados («Killed») | `sudo dmesg \| grep -i "out of memory"` | Crear la memoria de intercambio (guía, B2). |
| Certificado vencido | `sudo certbot certificates` | `sudo certbot renew` y `sudo systemctl reload nginx`. |
| Sospecha de acceso indebido | Registros de Nginx (`/var/log/nginx/access.log`), bloqueos de inicio de sesión y la auditoría del SGR (quién registró, corrigió o editó). | Desactivar la cuenta afectada, rotar credenciales (guía, Parte E), conservar los registros, informar al líder técnico y a la contraparte y evaluar la obligación de informar según la normativa chilena de protección de datos personales. |

Después de cada incidente crítico se registra qué pasó, la causa, cómo se
resolvió y qué se cambia para que no se repita (sección 14).

---

## 10. Seguridad en la operación

- **Secretos**: solo en el `.env` del servidor (permisos 600) y en el gestor de
  contraseñas del equipo. Nunca en el repositorio, en el informe ni en chats.
  El repositorio es público.
- **Llave SSH**: solo la tienen los administradores. Se cambia cuando alguien
  deja el equipo y al transferir el sistema (guía, Parte E, paso 5).
- **Puerto 22**: limitado a las IP del equipo en el grupo de seguridad. 3306
  (MariaDB) y el socket de Gunicorn nunca se exponen.
- **Cuentas del SGR**: cada persona usa su propia cuenta y con el menor
  perfil que necesita. Las cuentas de demostración se desactivan antes del
  uso real (ver [demostración y limpieza](DEMOSTRACION_Y_LIMPIEZA.md)).
- **Revisión mensual** con `check --deploy` y actualizaciones de seguridad
  (sección 5).
- **Datos personales**: los respaldos y exportaciones tienen RUT, nombres y
  teléfonos. Se guardan con acceso restringido y se borran cuando ya no se
  necesitan.
- **Auditoría**: no se borran los registros de quién cargó, corrigió o
  verificó cada actividad y compromiso.
- Las vulnerabilidades se reportan como indica [`SECURITY.md`](../SECURITY.md).

---

## 11. Indicadores de mantención

| Indicador | Meta | Cómo se mide |
|---|---|---|
| Pruebas automatizadas aprobadas | 100 % en cada PR | GitHub Actions |
| Respaldos diarios exitosos | 100 % | `systemctl list-timers` y archivos en `~/backups` |
| Restauración probada | 1 vez al mes | Registro de la sección 14 |
| Tiempo de recuperación (RTO) | 2 horas o menos | Simulacro anual |
| Componentes sin soporte | 0 (hoy: 1, MariaDB 10.5) | Tabla de la sección 7 |
| Vulnerabilidades conocidas sin resolver por más de 30 días | 0 | Avisos de GitHub y `dnf check-update --security` |
| Incidentes críticos resueltos el mismo día | 100 % | Registro de la sección 14 |
| Disponibilidad del sitio en días hábiles | 99 % | Monitor externo de disponibilidad (sección 16) y registro de incidentes |
| Casos de soporte con primera respuesta dentro del plazo | 95 % | Fechas de los *issues* (sección 18.3) |

---

## 12. Plan de transferencia

### 12.1 Qué se entrega

| Elemento | Cómo se entrega | Cómo se verifica |
|---|---|---|
| Código fuente con su historial | Repositorio de GitHub: transferencia a una organización de la municipalidad, o copia en ella | `git clone` y GitHub Actions en verde |
| Base de datos | Respaldo `.sql.gz` con su suma SHA-256 | Restauración en una base de prueba y conteo de tablas y registros |
| Evidencias (`media/`) | Archivo `.tar.gz` con su suma SHA-256 | Abrir algunas evidencias desde el SGR |
| Configuración | `eva.conf`, `gunicorn.service` y `.env.example` | El receptor genera **sus propios** secretos (guía, A4 y Parte E) |
| Documentación | `README.md`, guía de instalación, este plan, diagramas, `SECURITY.md`, demostración y limpieza, planillas de pruebas | Revisión con el receptor (sección 12.2) |
| Infraestructura | Cuenta de AWS institucional del receptor (la actual es de laboratorio académico y vence con el curso) | Instalación nueva siguiendo la guía, Parte B |
| Dominio | Dominio institucional en lugar de `sslip.io` | Certificado nuevo y `ALLOWED_HOSTS` actualizados (guía, B9) |
| SGR Móvil | Código fuente, APK firmado e instrucciones de compilación. La llave de firma (*keystore*) se entrega por un canal seguro, nunca por correo ni chat. | Compilar e instalar la aplicación apuntando al servidor del receptor (guía, F2) |
| Cuentas | Cuenta de Administrador nominativa para el receptor | Ingreso con la cuenta nueva |

### 12.2 Etapas

| Etapa | Duración | Actividades | Resultado |
|---|---|---|---|
| 1. Preparación | 1 semana | Congelar cambios funcionales, cerrar los PR abiertos, resolver los riesgos altos de la sección 13, etiquetar la versión y actualizar la documentación | Versión estable, etiquetada y documentada |
| 2. Traspaso técnico | 1 semana | Sesiones con el equipo receptor: arquitectura (diagramas), instalación desde cero **hecha por el receptor** con la guía, despliegue, respaldo y restauración, y respuesta a incidentes | El receptor instala, despliega y restaura sin ayuda |
| 3. Capacitación de usuarios | 1 a 2 semanas | Una sesión por perfil (ver abajo), con las cuentas reales y sin datos de demostración | Usuarios que completan su flujo principal |
| 4. Operación asistida | 2 a 4 semanas | El receptor opera y el equipo saliente acompaña; las consultas se registran como *issues* | Incidencias resueltas y documentación corregida |
| 5. Cierre | 1 día | Acta de entrega, rotación de todas las credenciales y retiro de los accesos del equipo saliente (AWS, GitHub, SSH, SGR) | Sistema bajo responsabilidad del receptor |

Contenido de la capacitación por perfil:

- **Administrador**: usuarios y perfiles, cargos, períodos, catálogo de
  actividades, metas y asignaciones, configuración de la matriz (bonos,
  descuentos y tope) y cierre de períodos.
- **Coordinador (delegado)**: verificación de actividades, ausencias,
  felicitaciones y reclamos, tubo de seguimiento, puntaje del equipo y
  semáforo, registro a nombre de un funcionario.
- **Funcionario**: registro diario de actividades y evidencias, «Mi
  matriz», tubo de seguimiento y uso de SGR Móvil.

### 12.3 Criterios de aceptación

La transferencia se da por aceptada cuando:

1. El receptor instaló el sistema en un entorno nuevo **siguiendo solo la
   guía**. Cada ayuda que necesitó se registró como defecto de la guía y se
   corrigió.
2. La batería de pruebas pasa completa en su entorno.
3. Restauró un respaldo y los conteos coinciden con el original.
4. Hizo un despliegue de prueba y una vuelta atrás.
5. Cada perfil completó su flujo principal en la capacitación.
6. Se rotaron todas las credenciales y se retiraron los accesos del equipo saliente.
7. No quedan riesgos de prioridad alta abiertos en la sección 13, o la
   contraparte los aceptó por escrito.

### 12.4 Lista de verificación

- [ ] PR abiertos cerrados o fusionados y versión etiquetada.
- [ ] MariaDB migrada a una versión con soporte (sección 7).
- [ ] Respaldo automático diario activo y copia fuera del servidor (guía, D2).
- [ ] Memoria de intercambio creada (guía, B2).
- [ ] `check --deploy` solo con W005, W008 y W021.
- [ ] Datos de demostración retirados y cuentas de demostración desactivadas.
- [ ] Reglas de negocio pendientes resueltas con la contraparte (sección 13, R-07).
- [ ] Repositorio transferido o copiado a la organización del receptor.
- [ ] Respaldo final de la base y de `media/` entregado con sus sumas SHA-256.
- [ ] SGR Móvil entregado (código, APK y llave de firma por canal seguro).
- [ ] Instalación desde cero hecha por el receptor (registro de pruebas de la guía).
- [ ] Capacitación de los tres perfiles realizada.
- [ ] Credenciales rotadas: SGR, MariaDB, `SECRET_KEY`, correo y llave SSH.
- [ ] Accesos del equipo saliente retirados: AWS, GitHub, SSH y cuentas del SGR.
- [ ] Acta de entrega firmada.

### 12.5 Acta de entrega (plantilla)

| Elemento | Entrega (nombre) | Recibe (nombre) | Fecha | Observaciones |
|---|---|---|---|---|
| Código fuente y documentación | | | | |
| Base de datos y evidencias | | | | |
| Infraestructura y dominio | | | | |
| SGR Móvil | | | | |
| Capacitación de usuarios | | | | |
| Rotación de credenciales y retiro de accesos | | | | |

Titulares y suplentes después de la entrega:

| Rol | Titular | Suplente |
|---|---|---|
| Administrador del servidor | | |
| Mantención del código | | |
| Administrador del SGR | | |

---

## 13. Riesgos y deuda técnica conocida

| Id | Riesgo | Impacto | Mitigación | Prioridad |
|---|---|---|---|---|
| R-01 | MariaDB 10.5 ya no recibe parches de seguridad. | Fallas de seguridad sin corrección; impide actualizar Django. | Migrar a MariaDB 11.4 (sección 7). | Alta |
| R-02 | Respaldos manuales y guardados solo en la misma instancia. | Si se pierde la instancia, se pierden la base y los respaldos. | Respaldo diario y copia semanal fuera del servidor (guía, D2). | Alta |
| R-03 | Servidor único con 1 GiB de RAM y sin memoria de intercambio. | Caídas por falta de memoria con carga alta. | Memoria de intercambio (guía, B2); medir con la prueba de estrés (`tools/prueba_estres.py`). | Media |
| R-04 | Cuenta de AWS de laboratorio: la instancia se apaga sola y la cuenta vence con el curso. | Sistema no disponible; pérdida de la instancia al terminar el curso. | Transferir a una cuenta institucional (sección 12). | Alta para la transferencia |
| R-05 | Dominio `sslip.io` gratuito y de terceros. | Si el servicio deja de funcionar, se pierde el acceso por HTTPS. | Dominio institucional. | Media |
| R-06 | Conocimiento concentrado: AWS y SGR Móvil dependen de una sola persona. | Sin esa persona no se puede desplegar ni compilar la aplicación. | Este plan, los diagramas y las sesiones de traspaso con titular y suplente. | Media |
| R-07 | Reglas de negocio por confirmar: ponderación de Gestión y Planificación (85 %), objetivo del semáforo con ausencias, meta de emergencias sin casos, funcionarios ausentes todo el período y feriados trasladables. | Puntajes que la contraparte podría no reconocer. | Revisar con la contraparte; las pruebas CP-IGN-058, 059 y 066 documentan el comportamiento actual. | Media |
| R-08 | Repositorio público con historial. | Riesgo de publicar secretos por error. | No subir secretos (ya ocurrió una vez y se revocó, ver `SECURITY.md`); para la operación real, evaluar un repositorio privado. | Media |
| R-09 | Datos personales en respaldos y exportaciones. | Exposición de RUT, nombres y teléfonos. | Permisos 700 y 600, copias cifradas y borrado de lo que no se necesita. | Media |

---

## 14. Registro de mantenciones

Agregar una fila por cada despliegue, incidente, prueba de restauración o
tarea mensual.

| Fecha | Tipo | Descripción | Responsable | Respaldo previo | Resultado |
|---|---|---|---|---|---|
| 25-11-2026 | Despliegue | Commit `1a9b883` (PR #30, diseño responsivo y contraste) | Ignacio Figueroa | `evaluacion_db_pre_pr30_…sql` | Correcto |
| 26-11-2026 | Prueba de restauración | Caso CM-008: restauración en `restauracion_prueba` | Ignacio Figueroa | `cm008_respaldo_…sql` | 44 tablas y 4.319 registros idénticos |
| 30-11-2026 | Despliegue | PR #39 (Swagger documenta el 401) | Equipo | `evaluacion_db_pre_pr39_…sql` | Correcto |
| 08-12-2026 | Despliegue | Integración EVA 4 (PR #50), con las migraciones `actividadesAPP 0003` y `tubo_gestionAPP 0008` a `0010` | José Ignacio Villalobos | Respaldo completo en `~/respaldos_sgr/` con SHA-256 | 0 migraciones pendientes al 11-12-2026 |
| 11-12-2026 | Revisión preventiva | Revisión del servidor en modo lectura para este plan: versiones, servicios, certificado, respaldos, permisos y ciclo de vida | Ignacio Figueroa | No aplica (sin cambios) | Riesgos R-01 a R-03 registrados |
| 13-12-2026 | Despliegue | PR #51 a #54 (pruebas OWASP, validación de cálculos, documentación y pruebas de navegador) | Equipo | `~/respaldos_sgr/pre_pr51_54_…` | Correcto |
| 13-12-2026 | Despliegue | Commit `ff3ab86`: perfiles «Coordinador» y «Funcionario» en pantalla | Equipo | `~/respaldos_sgr/pre_nombres_perfiles_…` | Correcto; 0 migraciones pendientes al 16-12-2026 |
| 14-12-2026 | Prueba de carga | Caso CM-006 (DEF-20) en el servidor en uso, con una cuenta de prueba: 50 inicios de sesión en 5 s y llegada escalonada en 60 s | Ignacio Figueroa | No aplica (sin cambios) | p95 global de 2,11 s y 1,26 s; el inicio de sesión sigue lento con carga (DEF-20 abierto) |
| 16-12-2026 | Fusión | PR #55 (cierre de conexiones en las pruebas con MariaDB) y PR #56 (Django 5.2.20) en `main` (`71615e2`) | José Ignacio Villalobos (fusión) e Ignacio Figueroa (revisión) | No aplica (sin cambios en el servidor) | 1.021 pruebas de Django y 21 de navegador OK |
| 16-12-2026 | Revisión preventiva | Servidor en modo lectura y verificación B8 desde afuera: servicios, disco, certificado, migraciones y direcciones | Ignacio Figueroa | No aplica (sin cambios) | Correcto (antes del despliegue de `71615e2`) |
| 16-12-2026 | Despliegue | Commit `71615e2`: PR #55 y #56 (Django 5.2.20) | José Ignacio Villalobos | `~/respaldos_sgr/seguridad_eva4…` | Correcto |
| 17-12-2026 | Verificación | Verificación B8 después del despliegue, desde fuera de AWS y por SSH en modo lectura | Ignacio Figueroa | No aplica (sin cambios) | Correcto: Django 5.2.20, servicios activos, 0 migraciones pendientes y `check --deploy` sin errores |
| 17-12-2026 | Fusión | PR #58 (pruebas de seguridad de la API y tokens sin caché), #59 (manual de usuario) y #60 (seguridad y normativas), de Camilo Villalobos, en `main` (`e596eaf`) | Ignacio Figueroa (revisión y fusión) | No aplica (sin cambios en el servidor) | 1.036 pruebas de Django y 21 de navegador OK; flujo de SGR Móvil sin cambios |

---

## 15. Recursos

### 15.1 Personas

Dedicación estimada para la operación normal, calculada con el calendario de
la sección 5. No incluye el desarrollo de mejoras.

| Rol | Operación normal | Transferencia (sección 12.2) |
|---|---|---|
| Administrador del servidor (líder técnico) | 4 horas al mes: despliegues, actualizaciones, certificado, respaldos y copia externa | 20 horas: traspaso técnico y operación asistida |
| Mantención del código | Según la demanda; como referencia, 8 horas al mes de correcciones | 10 horas: recorrido del código con el receptor |
| Calidad | 3 horas al mes: revisiones semanales, prueba de restauración y batería del cierre de período | 10 horas: instalación de prueba, restauración y criterios de aceptación |
| Seguridad | 2 horas al mes: dependencias, `check --deploy` y avisos de GitHub | 4 horas: rotación de credenciales y retiro de accesos |
| Administrador del SGR (municipal) | 2 horas al mes y 4 horas por cada cierre de período | 8 horas: capacitación del perfil Administrador |
| Primer nivel de soporte | Según la demanda (sección 18) | Capacitación de usuarios (sección 12.2, etapa 3) |

Conocimientos que necesitan el administrador del servidor y quien mantenga el
código: Linux por línea de comandos, Git y GitHub, Python y Django, MariaDB
(respaldo y restauración), Nginx y certificados HTTPS. La guía de
instalación trae los comandos de cada tarea.

### 15.2 Infraestructura y servicios

| Recurso | Durante el proyecto | Recomendado para la operación real |
|---|---|---|
| Servidor | EC2 t3.micro (2 vCPU, 1 GiB de RAM, disco de 8 GB) en una cuenta de laboratorio | EC2 t3.small (2 GiB) en una cuenta institucional, o t3.micro con memoria de intercambio si una nueva prueba de carga lo permite (R-03 y DEF-20). Disco gp3 de 20 GB. |
| Respaldos | En la misma instancia | Además, un *bucket* S3 privado y cifrado, con borrado automático según la sección 8 |
| Dominio | `sslip.io` (gratuito, de terceros) | Subdominio institucional de la municipalidad |
| Certificado HTTPS | Let's Encrypt | Let's Encrypt, sin costo |
| Correo saliente | Configurable en el `.env` (`EMAIL_*`), para recuperar contraseñas | Cuenta de correo institucional para el SGR |
| Código e integración continua | GitHub público y GitHub Actions | Organización de GitHub de la municipalidad (sección 12.1) |
| Equipos de los usuarios | Navegador actualizado y teléfono Android para SGR Móvil | Igual |

### 15.3 Costo mensual referencial

Precios de lista de AWS en `us-east-1` (Linux, bajo demanda), consultados en
diciembre de 2026. Son una referencia: antes de contratar, hay que
confirmarlos en la [calculadora de AWS](https://calculator.aws/) para la
región que elija la municipalidad.

| Ítem | t3.micro (actual) | t3.small (recomendado) |
|---|---|---|
| Instancia (730 horas al mes) | USD 7,6 (0,0104 la hora) | USD 15,2 (0,0208 la hora) |
| Disco gp3 de 20 GB | USD 1,6 | USD 1,6 |
| Dirección IPv4 pública | USD 3,7 | USD 3,7 |
| Respaldos en S3 (unos 5 GB) | USD 0,1 | USD 0,1 |
| **Total aproximado** | **USD 13 al mes** | **USD 21 al mes** |

El dominio institucional, el certificado, GitHub y las herramientas de la
sección 16 no tienen costo de licencia. El costo principal son las horas de
las personas (sección 15.1).

---

## 16. Herramientas

| Herramienta | Para qué | Dónde se usa |
|---|---|---|
| GitHub (repositorio, *issues* y Pull Requests) | Código, solicitudes de cambio y revisión | Secciones 6 y 18 |
| GitHub Actions («Pruebas») | `check`, migraciones faltantes, batería de Django y 21 pruebas de navegador en cada PR | `.github/workflows/pruebas.yml` |
| Batería de pruebas de Django | Pruebas unitarias, de integración y de la API (1.036 al 17-12-2026) | `python manage.py test --settings=config.settings_pruebas` (guía, A7) |
| Selenium con Chrome o Edge | 21 pruebas de navegador: inicio de sesión, perfiles, actividades, evidencias y períodos | `--tag selenium` (guía, A7) |
| `tools/prueba_estres.py` | Prueba de carga (caso CM-006) | Antes de cambiar el tamaño del servidor o la cantidad de *workers* |
| Swagger y ReDoc (drf-spectacular) | Probar y documentar la API | `/api/swagger/` y `/api/redoc/` |
| Protocolo de pruebas (Excel) | Casos funcionales y manuales, resultados y defectos | Entregado con el informe de la EVA 4 |
| Consola de AWS | Encender la instancia, grupo de seguridad e IP elástica | Sección 9 |
| SSH con llave `.pem` | Administración y despliegue | Guía, Partes B y C |
| `systemctl` y `journalctl` | Estado y registros de Nginx, Gunicorn y MariaDB | Secciones 5 y 9 |
| `certbot` | Certificado HTTPS y su renovación | Sección 5 |
| `mariadb-dump`, `tar`, `gzip` y `sha256sum` | Respaldos con su suma de verificación | Sección 8 y guía, Parte D |
| phpMyAdmin por túnel SSH | Consultas puntuales a la base | Solo lectura, salvo una corrección aprobada |
| `dnf` | Actualizaciones del sistema operativo | Sección 5 |
| `pip list --outdated` y avisos de seguridad de GitHub | Dependencias de Python | Sección 5 |
| `manage.py check --deploy` | Configuración de seguridad de Django | Sección 5 |
| Comandos propios del SGR | `crear_roles` (permisos por perfil); `import_data` y `cargar_cargos_metas` (datos iniciales); `importar_organizaciones`; `cargar_datos_demo` y `limpiar_datos_prueba` (demostración) | Guía, Parte B |
| `docs/diagramas/generar_diagramas.py` | Regenerar los diagramas | [Diagramas](diagramas/README.md) |
| Gestor de contraseñas del equipo | Guardar los secretos | Secciones 8 y 10 |
| Monitor externo de disponibilidad (propuesto) | Avisar por correo si `/seguridad/login/` deja de responder | Revisión cada 5 minutos |

---

## 17. Continuidad operacional

Cómo sigue trabajando la municipalidad si el SGR no está disponible y cómo se
vuelve a la normalidad. Complementa los respaldos (sección 8) y la respuesta
a incidentes (sección 9).

### 17.1 Escenarios

| Escenario | Efecto | Mientras dura | Recuperación | Objetivo |
|---|---|---|---|---|
| Caída del sitio (instancia apagada, o Gunicorn o MariaDB detenidos) | Sin web ni SGR Móvil | Registro manual de contingencia (17.2) | Sección 9 | El mismo día |
| Pérdida de la instancia o del disco | Sin sistema; se pierde lo que no esté respaldado fuera | Registro manual de contingencia | Instalación nueva (guía, Parte B) y último respaldo externo (guía, Parte D) | 4 horas (RTO); hasta 24 horas de datos (RPO) |
| Datos dañados por un error o una migración | Registros o puntajes errados | Seguir registrando si el error no afecta el registro | Volver atrás (guía, Parte C), restaurar el respaldo previo y recargar lo posterior | 2 horas |
| Fin de la cuenta de laboratorio de AWS | Sistema no disponible al terminar el curso | — | Transferencia a una cuenta institucional antes de esa fecha (sección 12) | Antes del cierre del curso |
| Falla del dominio `sslip.io` | El nombre no resuelve y el certificado deja de servir | Registro manual de contingencia | Dominio institucional, certificado nuevo y `ALLOWED_HOSTS` (guía, B9) | 1 día hábil |
| Credenciales expuestas o acceso indebido | Riesgo para los datos personales | Desactivar las cuentas afectadas | Rotación de credenciales (guía, Parte E) y sección 9 | El mismo día |
| Ausencia del único administrador (R-06) | No se puede desplegar ni restaurar | Uso normal; los cambios esperan | Suplente con acceso y esta documentación (sección 12.5) | — |

### 17.2 Registro manual de contingencia

Si el SGR no está disponible, cada funcionario anota sus actividades en una
planilla de la delegación con las columnas del registro diario: fecha,
código de la actividad del catálogo, detalle, solicitante (tipo, nombre, RUT
y teléfono) y si va al tubo de seguimiento. Las evidencias (PDF o imágenes)
se guardan aparte para adjuntarlas al cargar.

Al volver el servicio, cada funcionario carga lo anotado. **Límite del
sistema:** una actividad de lunes a domingo solo se puede ingresar hasta el
lunes siguiente (`fecha_cierre_semana` en `actividadesAPP/models.py`). Si la
caída impide cargar antes de ese lunes, el sistema rechaza esos registros. En
ese caso, la contraparte decide cómo se reconocen y queda anotado en la
sección 14. Cualquier excepción en el sistema pasa por la gestión de cambios
(sección 6), nunca por una modificación directa en la base de datos.

No se cierra un período mientras haya registros de contingencia sin cargar.

### 17.3 Comunicación

1. Quien detecta la falla avisa al primer nivel de soporte (sección 18).
2. El administrador del servidor confirma el diagnóstico y estima el tiempo
   de recuperación.
3. El Administrador del SGR avisa a los coordinadores, y ellos a sus
   equipos, que usen el registro manual.
4. Al volver el servicio se avisa por el mismo canal y se fija el plazo para
   cargar lo anotado.
5. El incidente se registra en la sección 14 con su causa y la mejora.

### 17.4 Pruebas de continuidad

La prueba mensual de restauración y el simulacro anual de la sección 5
ponen a prueba este plan. En el simulacro se mide el tiempo real de
recuperación y se compara con el RTO de la sección 8.

---

## 18. Soporte

### 18.1 Niveles

| Nivel | Quién | Qué atiende | Ejemplos |
|---|---|---|---|
| 0. Autoayuda | El propio usuario | Manual de usuario y recuperación de contraseña por correo | «Olvidé mi contraseña» |
| 1. Mesa de ayuda | Administrador del SGR | Cuentas, perfiles, cargos, períodos, metas y dudas de uso | Cuenta bloqueada, no ve un menú, no puede editar un período cerrado |
| 2. Soporte de la aplicación | Mantención del código y Calidad | Errores y cálculos | Error 500, puntaje que no corresponde |
| 3. Infraestructura | Administrador del servidor | Caídas, certificado, respaldos y seguridad | Error 502, disco lleno, certificado vencido |

Cada nivel resuelve lo que puede y escala al siguiente con el caso ya
registrado.

### 18.2 Canales y horario

- **Registro**: cada caso queda como *issue* en GitHub (o en la mesa de ayuda
  municipal después de la transferencia), con la etiqueta de su prioridad.
- **Contacto de los usuarios**: correo de soporte del SGR, que se define en el
  acta de entrega (sección 12.5).
- **Urgencias** (prioridad crítica): llamada directa al administrador del
  servidor y, si no responde, a su suplente.
- **Horario**: días hábiles, en horario municipal. Los casos críticos se
  atienden el mismo día.
- Nunca se piden ni se envían contraseñas por estos canales.

### 18.3 Tiempos de atención

Según las prioridades de la sección 4:

| Prioridad | Primera respuesta | Solución o alternativa |
|---|---|---|
| Crítica | 1 hora hábil | El mismo día |
| Alta | 4 horas hábiles | 2 días hábiles |
| Media | 1 día hábil | En la próxima versión |
| Baja | 3 días hábiles | Se prioriza con la contraparte |

### 18.4 Cómo reportar un problema

Datos mínimos del caso: perfil del usuario, pantalla o dirección, qué hizo,
qué esperaba, qué pasó, fecha y hora, y una captura sin datos personales a la
vista. Sin contraseñas ni RUT completos.

### 18.5 Respuestas frecuentes del primer nivel

| Consulta | Respuesta |
|---|---|
| «Mi cuenta está bloqueada» | Tras 5 intentos fallidos, el inicio de sesión se bloquea por 15 minutos. Esperar y reintentar, o recuperar la contraseña. |
| «No veo una opción del menú» | El menú depende del perfil (Administrador, Coordinador o Funcionario). Revisar el perfil de la cuenta en Seguridad › Usuarios. |
| «No puedo editar el período» | Un período cerrado ya no se modifica: es una regla, no un error. |
| «No puedo cargar una actividad de la semana pasada» | Las actividades se ingresan hasta el lunes siguiente (sección 17.2). |
| «Mi actividad no suma puntaje» | Solo suman las actividades aprobadas por el coordinador que puntúan y están dentro del período. Revisar su estado de verificación. |
| «SGR Móvil me pide iniciar sesión otra vez» | El acceso dura 30 minutos y se renueva solo hasta 8 horas; después hay que volver a ingresar. |

### 18.6 Después de la transferencia

Durante la operación asistida (sección 12.2, etapa 4), el equipo saliente
atiende los niveles 2 y 3 junto al receptor. Desde el cierre, todos los
niveles quedan a cargo del receptor, con los titulares y suplentes del acta
(sección 12.5).
