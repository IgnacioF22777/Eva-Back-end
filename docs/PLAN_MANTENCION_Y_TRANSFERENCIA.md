# Plan de mantención y transferencia del SGR

Sistema de Gestión de Resultados (SGR), Municipalidad de La Serena.

| | |
|---|---|
| Versión | 1.0, 11-12-2026 |
| Elaboró | Ignacio Figueroa (calidad del software y documentación técnica) |
| Revisa | José Ignacio Villalobos (líder técnico y administrador de AWS) |
| Estado del sistema | `main` en el commit `852a640` (integración EVA 4), desplegado el 08-12-2026 |

Documentos relacionados: [guía de instalación](GUIA_INSTALACION.md),
[diagramas](diagramas/README.md), [demostración y limpieza](DEMOSTRACION_Y_LIMPIEZA.md),
[`README.md`](../README.md) y [`SECURITY.md`](../SECURITY.md).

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

Datos verificados en el servidor el 11-12-2026 (SSH en modo lectura y
`dnf supportinfo`).

| Componente | Versión o detalle | Ubicación | Soporte hasta |
|---|---|---|---|
| Código fuente | Django 5.2 LTS, 16 aplicaciones | GitHub `IgnacioF22777/Eva-Back-end` (público), rama `main` | — |
| Integración continua | GitHub Actions «Pruebas»: `check`, migraciones faltantes y batería completa | `.github/workflows/pruebas.yml` | — |
| Servidor | EC2 t3.micro (2 vCPU, 1 GiB, disco de 8 GB), `us-east-1d` | Instancia `i-0f23821287dc77046`, IP elástica `44.217.180.71`, grupo de seguridad `launch-wizard-1` | — |
| Sistema operativo | Amazon Linux 2023.12 | — | 30-06-2029 |
| Servidor web | Nginx 1.30.4 (HTTP → HTTPS, HTTP/2) | `/etc/nginx/conf.d/eva.conf` | 30-06-2029 |
| Servidor de aplicación | Gunicorn 23.0.0, 3 *workers*, servicio `systemd` | `/etc/systemd/system/gunicorn.service` | — |
| Lenguaje | Python 3.13.15 | `~/Eva-Back-end/venv313` | 30-06-2029 (paquete de Amazon Linux) |
| Framework | Django 5.2.19 LTS | `requirements.txt` | Abril de 2028 |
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
| Seguridad | Camilo | Permisos por perfil, pruebas OWASP y Selenium, revisión de dependencias. |
| Infraestructura y documentación final | Orlando Iribarren | Informe final y manuales, revisión integral de pantallas por perfil e integración de los PR de la EVA 4. |
| Contraparte municipal | Municipalidad de La Serena | Dueña de las reglas de negocio (matriz, ponderaciones, feriados). Aprueba los cambios funcionales y recibe el sistema. |
| Administrador del SGR | Usuario con perfil Administrador | Usuarios, períodos, metas, configuración de la matriz y cierre de períodos, desde la interfaz web. |

Después de la transferencia, cada rol técnico debe tener **un titular y un
suplente** con nombre, registrados en el acta de entrega (sección 12.5).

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
git tag -a despliegue-2026-12-08 852a640 -m "Integración EVA 4"
git push origin despliegue-2026-12-08
```

---

## 7. Ciclo de vida de los componentes

Fechas consultadas el 11-12-2026 con `dnf supportinfo` en el servidor y en
[djangoproject.com](https://www.djangoproject.com/download/).

| Componente | Versión actual | Fin de soporte | Acción | Cuándo |
|---|---|---|---|---|
| MariaDB | 10.5.29 | **Vencido (24-06-2025)**: ya no recibe parches de seguridad | Migrar a MariaDB 11.4 (paquete `mariadb114-server`, soporte hasta el 29-05-2029) | Antes de la transferencia |
| Django | 5.2.19 LTS | Abril de 2028 | Migrar a Django 6.2 LTS (sale en abril de 2027, soporte hasta abril de 2030). Las versiones nuevas de Django no aceptan MariaDB 10.5, por lo que la migración de MariaDB va primero. | Segundo semestre de 2027 |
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

| | Hoy (11-12-2026) | Objetivo |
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
- **Supervisor (delegado)**: verificación de actividades, ausencias,
  felicitaciones y reclamos, tubo de seguimiento, puntaje del equipo y
  semáforo, registro a nombre de un funcionario.
- **Administrativo**: registro diario de actividades y evidencias, «Mi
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
