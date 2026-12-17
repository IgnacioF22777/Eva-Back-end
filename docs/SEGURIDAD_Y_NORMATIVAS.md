# Seguridad del SGR: OWASP, normativas y estándares aplicados

**Responsable:** Camilo Villalobos (seguridad) · **Fecha:** 16-12-2026 · **Versión revisada:** `main` en `71615e2` (16-12-2026) y las ramas pendientes indicadas en la sección 6

Documentos relacionados: [Matriz de roles y permisos](MATRIZ_ROLES_PERMISOS.md) · [Revisión de seguridad de la API](pruebas/REVISION_SEGURIDAD_API.md) · [Política e incidentes](../SECURITY.md) · [Plan de mantención](PLAN_MANTENCION_Y_TRANSFERENCIA.md)

---

## 1. Qué protege el SGR

El SGR trata tres tipos de información que hay que proteger:

| Información | Ejemplos | Por qué importa |
|---|---|---|
| Datos de vecinos | Nombre, teléfono y RUT (opcional) de quien fue atendido, reportes, niños inscritos en campañas | Son **datos personales** de terceros (sección 2.2) |
| Desempeño de funcionarios | Actividades, metas, puntaje, ausencias, felicitaciones y reclamos | Afecta la evaluación de las personas; solo debe verlo quien corresponde |
| Evidencias | Fotos, actas y documentos adjuntos | Pueden contener datos personales y respaldan decisiones municipales |

Los principios que guían la seguridad del sistema son tres:

- **Mínimo privilegio:** cada perfil ve y hace solo lo necesario. El detalle está en la matriz de roles.
- **Ámbito por delegación:** nadie ve datos de otra delegación salvo el Administrador.
- **Trazabilidad:** queda registro de quién hizo qué y cuándo, y nada se borra físicamente desde las pantallas.

---

## 2. Normativa chilena aplicable

### 2.1 Ley 21.459, de delitos informáticos (2022)

La ley tipifica como delitos, entre otros, el ataque a la integridad de un sistema informático (art. 1°), el acceso ilícito (art. 2°), la interceptación ilícita (art. 3°) y el ataque a la integridad de los datos informáticos (art. 4°). Para el SGR significa dos cosas:

**a) El sistema debe hacer difícil cometer estos delitos en su contra:**

| Artículo | Qué sanciona | Control del SGR | Prueba |
|---|---|---|---|
| Art. 1° · integridad del sistema | Obstaculizar o impedir el funcionamiento | Bloqueo tras 5 intentos fallidos, límite y tipo de archivo en las evidencias, dependencias sin vulnerabilidades conocidas | CP-OWASP-015, 016, 020 y 021, CP-E4-004 y 005 |
| Art. 2° · acceso ilícito | Entrar sin autorización o excediéndola, superando barreras técnicas | Inicio de sesión obligatorio, perfiles, ámbito por delegación y tokens firmados que vencen | CP-OWASP-001 a 007, CP-API-SEG-001 a 006 |
| Art. 3° · interceptación | Captar datos que se transmiten | HTTPS con HSTS, cookies `Secure` y `HttpOnly`, y tokens que no se guardan en caché | CP-API-SEG-007, verificación del servidor en la guía de instalación |
| Art. 4° · integridad de los datos | Alterar, dañar o suprimir datos | Protección CSRF, consultas parametrizadas, separación de funciones y baja lógica | CP-OWASP-009 a 012 |

**b) Las pruebas de seguridad del equipo se hicieron dentro de la ley.** Todas las pruebas de ataque se ejecutaron sobre copias propias del sistema (bases de prueba y servidor de demostración local), con autorización del equipo y sin tocar sistemas de terceros ni datos reales. Esto se ajusta a la excepción del art. 16 para quien actúa autorizado.

### 2.2 Ley 19.628 de protección de datos personales y su reforma, la Ley 21.719

- **Hoy rige la Ley 19.628.** Obliga a tratar los datos personales solo para el fin con que se recogieron y a cuidarlos con diligencia.
- **La Ley 21.719**, publicada el 13-12-2024, reforma completamente la Ley 19.628 y crea la Agencia de Protección de Datos Personales. Debía entrar en vigencia el 1-12-2026, pero **la Ley 21.855, publicada el 23-11-2026, la postergó hasta el 15 de octubre de 2027.** La municipalidad debe estar preparada para esa fecha.

Cómo se aplica en el SGR:

| Principio | Qué hace el SGR | Pendiente para la municipalidad |
|---|---|---|
| Finalidad | Los datos del vecino se piden solo para contactarlo y respaldar la atención | Informar la finalidad al vecino al atenderlo |
| Proporcionalidad o minimización | El RUT del vecino es **opcional**. Las demostraciones y pruebas usan solo datos inventados | Revisar periódicamente si cada dato sigue siendo necesario |
| Seguridad | Control de acceso por perfil y delegación, HTTPS, contraseñas con hash, respaldos y pruebas OWASP | Mantener el plan de mantención y los respaldos |
| Confidencialidad | Cada funcionario ve solo su delegación; la API entrega los mismos datos que la web y nunca claves ni hashes | Firmar compromisos de confidencialidad con quienes usan el sistema |
| Derechos del titular (acceso, rectificación, supresión, oposición, portabilidad) | Los registros se pueden consultar, corregir y dar de baja | Definir el procedimiento municipal para atender solicitudes y quién responde |

### 2.3 Ley 21.663, marco de ciberseguridad (2024)

Las **municipalidades forman parte de la Administración del Estado** para esta ley, así que la Municipalidad de La Serena está obligada por ella. La ley creó la Agencia Nacional de Ciberseguridad (ANCI), que regula, fiscaliza y sanciona, y exige aplicar medidas de seguridad de forma permanente y reportar los incidentes.

Lo que el SGR aporta:

- Medidas de seguridad permanentes, documentadas en este documento y en el plan de mantención.
- Un registro del incidente de la llave SSH (2026), con su contención y su causa raíz, en `SECURITY.md`. Sirve de modelo para documentar incidentes futuros.
- Registros del sistema y del servidor para investigar un incidente.

**Recomendación:** que la municipalidad incorpore el SGR a su procedimiento de **reporte de incidentes** ante el CSIRT Nacional, según el reglamento de reporte de la Ley 21.663, y nombre un responsable de la seguridad del sistema.

---

## 3. Estándares aplicados

### 3.1 OWASP Top 10

Las pruebas del proyecto se escribieron con la edición **2021** del OWASP Top 10. En noviembre de 2025 OWASP publicó la edición **2025**, que hoy es la vigente. La tabla muestra cómo queda cubierta cada categoría de la edición 2025 y su equivalente en 2021:

| OWASP Top 10:2025 | Equivalente 2021 | Control en el SGR | Pruebas |
|---|---|---|---|
| **A01 Control de acceso roto** | A01 (y A10 SSRF) | Perfiles, ámbito por delegación, protección contra IDOR, separación de funciones, CSRF y sin redirecciones abiertas. El SGR no hace peticiones a direcciones que entregue el usuario, así que no hay riesgo de SSRF | CP-OWASP-001 a 007, 011, 012 y 022, CP-API-SEG-001, 011 a 014 |
| **A02 Configuración insegura** | A05 | `DEBUG` apagado, HSTS, cabeceras anti-clickjacking y `nosniff`, sin Django Admin publicado, sin CORS abierto y errores sin detalles internos | CP-OWASP-013 y 014, CP-API-SEG-015, `manage.py check --deploy` |
| **A03 Fallas en la cadena de suministro de software** | A06 | Versiones fijas en `requirements.txt`, revisión con pip-audit y actualización de Django a 5.2.20 por 7 vulnerabilidades | CP-E4-004 y 005, pip-audit sin hallazgos tras la actualización |
| **A04 Fallas criptográficas** | A02 | HTTPS con Let's Encrypt, contraseñas con hash PBKDF2, JWT firmado y tokens sin caché | CP-OWASP-008, CP-API-SEG-003, 004 y 007 |
| **A05 Inyección** | A03 | Consultas del ORM parametrizadas y plantillas que escapan el HTML (contra XSS) | CP-OWASP-009 y 010 |
| **A06 Diseño inseguro** | A04 | Reglas de negocio en el servidor: tope de 7 registros diarios, semana cerrada, solo cuenta lo aprobado, campos protegidos al crear y validación del tipo de archivo | CP-API-SEG-013, CP-OWASP-020 y 021, pruebas de las reglas de negocio |
| **A07 Fallas de autenticación** | A07 | Bloqueo de 15 minutos tras 5 intentos (web y API), mensaje genérico, validadores de contraseña, clave temporal obligatoria de cambiar, sesión de 8 horas y tokens que se invalidan al cambiar la clave o desactivar la cuenta | CP-OWASP-015 a 019 y 023, CP-API-SEG-005, 006 y 008, CP-API-007 y 008 |
| **A08 Fallas de integridad de software o datos** | A08 | Cambios solo por Pull Request aprobado por otro integrante, CI en GitHub Actions y transacciones atómicas | Flujo de GitHub, `SECURITY.md` sección 6 |
| **A09 Fallas de registro y alertas** | A09 | Historial de asignaciones de compromisos, verificación con usuario y fecha, alertas de registros sospechosos y registros de Gunicorn y Nginx | Pruebas de alertas y de historial |
| **A10 Manejo indebido de condiciones excepcionales** | Nueva | Errores controlados en JSON para la API y páginas 403 y 404 sin detalles internos | CP-OWASP-014, CP-SEG-004 a 008 |

### 3.2 ISO/IEC 27001:2022 y 27002:2022

El SGR no busca una certificación ISO, pero sus controles siguen los de la norma ISO/IEC 27002:2022, que acompaña a la 27001:

| Control ISO/IEC 27002:2022 | Cómo se cumple en el SGR |
|---|---|
| 5.3 Segregación de funciones | Quien registra no verifica; los cambios de código los aprueba otro integrante |
| 5.15 Control de acceso y 5.18 Derechos de acceso | Perfiles, matriz de roles y ámbito por delegación |
| 5.17 Información de autenticación | Clave temporal que se debe cambiar, recuperación por correo con enlace de un solo uso y contraseñas solo con hash |
| 5.24 a 5.26 Gestión de incidentes | Registro del incidente de la llave SSH en `SECURITY.md` |
| 8.5 Autenticación segura | Bloqueo por intentos fallidos y JWT con vencimiento |
| 8.8 Gestión de vulnerabilidades técnicas | pip-audit, Bandit y actualización de dependencias (Django 5.2.20) |
| 8.9 Gestión de la configuración | Variables en `.env` fuera del repositorio y `check --deploy` |
| 8.13 Respaldo de la información | Procedimiento de respaldo, respaldo automático diario y prueba de restauración (guía de instalación, Parte D) |
| 8.15 Registro y 8.16 Monitoreo | Registros de la aplicación y del servidor, y alertas de registros sospechosos |
| 8.24 Uso de criptografía | HTTPS, HSTS y firma de tokens |
| 8.25 Ciclo de vida de desarrollo seguro, 8.28 Codificación segura y 8.29 Pruebas de seguridad | Ramas, Pull Requests con revisión, más de 1.000 pruebas automáticas y pruebas OWASP |
| 8.31 Separación de ambientes | Desarrollo local, pruebas (`settings_pruebas`) y producción en AWS separados |
| 8.32 Gestión de cambios | Flujo de ramas y Pull Requests, despliegue documentado y posibilidad de volver atrás |

### 3.3 Otros estándares técnicos

- **RFC 7519 (JWT):** tokens firmados con HS256 que vencen; se rechazan los que no tienen firma o tienen una firma falsa (CP-API-SEG-003 y 004).
- **RFC 6749 §5.1 (OAuth 2.0):** las respuestas que entregan tokens llevan `Cache-Control: no-store` (CP-API-SEG-007).

---

## 4. Controles implementados, en resumen

| Área | Control |
|---|---|
| Acceso | Inicio de sesión obligatorio, 3 perfiles, ámbito por delegación y separación de funciones |
| Contraseñas | Hash PBKDF2, mínimo 8 caracteres, sin claves comunes ni solo números, clave temporal y recuperación por correo |
| Fuerza bruta | 5 intentos fallidos bloquean 15 minutos, en la web y la API por igual |
| Sesión y tokens | Sesión de 8 horas; JWT de acceso de 30 minutos y de renovación de 8 horas, invalidados al cambiar la clave o desactivar la cuenta |
| Transporte | HTTPS con Let's Encrypt, HSTS y cookies `Secure` y `HttpOnly` |
| Formularios | CSRF obligatorio, escape de HTML y validación en el servidor |
| Archivos | Solo PDF, JPG y PNG de hasta 10 MB, que se descargan como adjunto con `nosniff` y solo dentro del ámbito |
| Datos | Baja lógica, transacciones atómicas e historial de cambios |
| Servidor | MariaDB sin acceso desde Internet, llaves SSH rotadas, `.env` fuera del repositorio y respaldos documentados |
| Desarrollo | Pull Requests con aprobación de otro integrante, CI con pruebas y revisión de dependencias |

---

## 5. Pruebas de seguridad realizadas

| Conjunto | Cantidad | Dónde está |
|---|---|---|
| Pruebas OWASP y de la Eva 4 | 26 (CP-OWASP-001 a 023 y CP-E4-001 a 003) | `seguridadAPP/test_owasp_eva4.py` |
| Dependencias | 2 (CP-E4-004 y 005) | `seguridadAPP/test_dependencias_eva4.py` |
| Revisión completa de la API | 15 (CP-API-SEG-001 a 015) | `apiAPP/test_seguridad_api_eva4.py` |
| Seguridad de la API por recurso | CP-API, CP-SEG, CP-ASG y CP-AVA | `apiAPP/` y `tubo_gestionAPP/` |
| Análisis estático | Bandit: sin hallazgos de severidad alta | — |
| Dependencias | pip-audit: 7 vulnerabilidades en Django 5.2.19, resueltas con 5.2.20 | — |

Todas las pruebas automáticas corren con `python manage.py test --settings=config.settings_pruebas` y en GitHub Actions en cada Pull Request.

---

## 6. Estado de integración de las correcciones de seguridad

| Corrección | Severidad | Estado al 16-12-2026 |
|---|---|---|
| Botones de servicios en delegaciones ajenas, portada con enlace a 403 y otros (DEF-E4-01 a 06) | Media o baja | **En `main`** desde el 13-12 (PR #51 a #54) |
| Pruebas OWASP CP-OWASP-001 a 023 | — | **En `main`** (PR #51) |
| Django 5.2.19 → 5.2.20 (7 vulnerabilidades) | Alta | **En `main`** desde el 16-12 (PR #56, aprobado por Ignacio). Falta confirmar el despliegue en el servidor |
| Tokens de la API sin `no-store` (SEG-API-01) y 15 pruebas de la API | Media | Rama `test/eva4-seguridad-api`, probada sobre `main` del 16-12: 1.036 pruebas OK. **Falta su PR** |
| Documentación Swagger pública (SEG-API-02) | Baja | Recomendación: pedir sesión en producción. Lo decide el equipo |
| `xml.etree` al importar planillas (Bandit, 4 avisos de severidad media) | Baja | Recomendación: usar `defusedxml`. Solo el Administrador sube planillas |
| MariaDB 10.5 sin soporte desde el 24-06-2025 | Media | Migración a 11.4 propuesta en el plan de mantención |
| Llave SSH expuesta (2026) | Alta | **Resuelto**: llave rotada y repositorio limpio (`SECURITY.md`) |

**Para confirmar la integración** cuando se fusione y despliegue:

```
# En main, después de fusionar
git pull
grep -i "^django==" requirements.txt          # debe decir 5.2.20
python manage.py test --settings=config.settings_pruebas

# En el servidor, después de desplegar
source venv/bin/activate && python -c "import django; print(django.get_version())"   # 5.2.20
curl -s -D - -o /dev/null -X POST https://44-217-180-71.sslip.io/api/token/ \
     -H "Content-Type: application/json" -d '{"username":"x","password":"x"}' | grep -i cache-control
# debe incluir no-store
```

---

## 7. Riesgos que quedan y recomendaciones

1. **Fusionar y desplegar** las correcciones de la sección 6 antes de entregar el sistema.
2. **Migrar MariaDB** a una versión con soporte (11.4 LTS).
3. **Definir con la municipalidad** quién atiende las solicitudes de datos personales y los reportes de incidentes (Leyes 21.719 y 21.663).
4. **Pedir sesión** para ver la documentación Swagger en producción.
5. **Repetir pip-audit y Bandit** cada mes y antes de cada despliegue, como dice el plan de mantención preventiva.
6. **Capacitar a los usuarios** para que no compartan claves y cierren sesión en los equipos compartidos.

---

## Fuentes

- Ley 21.459, que establece normas sobre delitos informáticos. Biblioteca del Congreso Nacional: https://www.bcn.cl/leychile/navegar?idNorma=1177743
- Ley 21.719, que regula la protección y el tratamiento de los datos personales: https://www.bcn.cl/balance-legislativo/detalle/ficha_LEY_21719_2024-12-13
- Ley 21.855, que posterga la vigencia de la Ley 21.719 al 15-10-2027: https://www.bcn.cl/leychile/navegar?idLey=21855
- Ley 21.663, marco de ciberseguridad: https://www.bcn.cl/leychile/navegar?idNorma=1202434
- OWASP Top 10:2025: https://owasp.org/Top10/2025/
- ISO/IEC 27002:2022, *Information security, cybersecurity and privacy protection — Information security controls*.
- IETF RFC 6749 (OAuth 2.0) y RFC 7519 (JSON Web Token).
