# Matriz de roles y permisos del SGR

**Responsable:** Camilo Villalobos (seguridad) · **Fecha:** 16-12-2026 · **Versión revisada:** `main` en `71615e2` (16-12-2026)

Esta matriz dice qué puede hacer cada perfil en el sistema. Se obtuvo de la definición de los roles en el código (`seguridadAPP/roles.py`), no de memoria. Si el código cambia, la matriz se vuelve a generar desde ahí, y las pruebas automáticas de la sección 5 avisan si un perfil gana o pierde un permiso que no debía.

## 1. Perfiles

| Perfil en pantalla | Grupo interno (código y API) | Quién lo usa | Alcance de datos |
|---|---|---|---|
| **Administrador** | `Administrador` | Encargado del sistema en la municipalidad | Todas las delegaciones |
| **Coordinador** | `Supervisor` | Delegado o jefe de una delegación | Solo su delegación |
| **Funcionario** | `Administrativo` | Personal de la delegación | Solo su delegación y, en sus actividades y su matriz, solo lo propio |

Los nombres en pantalla se cambiaron el 13-12-2026 para seguir la guía del cliente. Los grupos internos conservan el nombre anterior para no romper la API ni la app SGR Móvil.

## 2. Funcionalidades principales por perfil

**Sí** = puede hacerlo. **No** = el sistema responde 403 («No tiene permisos») o no muestra la opción.

| Funcionalidad | Administrador | Coordinador | Funcionario |
|---|:---:|:---:|:---:|
| Iniciar sesión, cambiar su contraseña y recuperarla por correo | Sí | Sí | Sí |
| Ver su panel (Mi panel) | Sí | Sí | Sí |
| Registrar actividades del día (requiere ficha de funcionario) | Sí | Sí | Sí |
| Editar sus propias actividades mientras no estén aprobadas | Sí | Sí | Sí |
| **Verificar actividades** (aprobar, rechazar o pedir antecedentes) | Sí | Sí, de su delegación y nunca las propias | No |
| Ver su matriz (puntaje y semáforo propios) | Sí | Sí | Sí |
| Ver el puntaje del equipo | Sí, de todas | Sí, de su delegación | No |
| Dashboard de la delegación | Sí | Sí | No |
| Alertas de registros sospechosos | Sí | Sí | No |
| Crear compromisos | Sí | Sí | Sí (nacen sin delegación, en rojo y a su nombre) |
| **Asignar compromisos** a un responsable | Sí | Sí, de su delegación | No |
| **Registrar avances de compromisos con evidencia** | Sí | No | Sí, de su delegación |
| Descargar evidencias | Sí | Sí, de su delegación | Sí, de su delegación |
| Registrar ausencias | Sí | Sí, de su delegación | No (solo las ve) |
| Registrar felicitaciones y reclamos | Sí | Sí, de su delegación | No (solo las ve) |
| Configurar los porcentajes de felicitaciones y reclamos | Sí | No | No |
| **Configurar períodos y metas por cargo** | Sí | No (solo las ve) | No (solo las ve) |
| **Asignar metas a un funcionario** | Sí | Sí, de su delegación | No |
| Catálogo de actividades | Sí | No (solo lo ve) | No (solo lo ve) |
| Delegaciones (crear o dar de baja) | Sí | No (solo las ve) | No (solo las ve) |
| Servicios de la delegación | Sí | Sí, de su delegación | No (solo los ve) |
| Usuarios (crear, editar, restablecer clave, desactivar) | Sí | No (solo los ve) | No |
| Roles, permisos y cargos | Sí | No | No |
| Usar la API y la app SGR Móvil | Sí, con los mismos permisos | Sí, con los mismos permisos | Sí, con los mismos permisos |

## 3. Permisos por módulo

Letras: **V** ver · **C** crear · **E** editar · **B** dar de baja. «Dar de baja» deja el registro inactivo sin borrarlo; se puede reactivar.

El Administrador tiene todos los permisos del sistema. Para el Coordinador y el Funcionario, el permiso vale **solo dentro de su delegación** (sección 4).

| Módulo | Administrador | Coordinador | Funcionario |
|---|:---:|:---:|:---:|
| Asignaciones de compromisos (historial) | V · C · E · B | V | V |
| Atención social | V · C · E · B | V · C · E · B | V · C · E |
| Ausencias | V · C · E · B | V · C · E | V |
| Avances de compromisos y evidencias | V · C · E · B | V · E · B | V · C |
| Campañas de regalos | V · C · E · B | V | V |
| Cartas (oficina de partes) | V · C · E · B | V · C · E · B | V · C · E |
| Catálogo de actividades | V · C · E · B | V | V |
| Compromisos (tubo de gestión) | V · C · E · B | V · C · E · B | V · C |
| Contactos de emergencia | V · C · E · B | V · C · E · B | V |
| Delegaciones | V · C · E · B | V | V |
| Derivaciones de reportes | V · C · E · B | V · C · E · B | V |
| Detalle de período | V · C · E · B | V | V |
| Felicitaciones y reclamos | V · C · E · B | V · C · E | V |
| Hitos territoriales | V · C · E · B | V · C · E · B | V |
| Membresías en juntas de vecinos | V · C · E · B | V · C · E | V |
| Metas por cargo | V · C · E · B | V | V |
| Metas por funcionario | V · C · E · B | V · C · E · B | — |
| Niños inscritos | V · C · E · B | V · C · E · B | V · C · E |
| Organizaciones comunitarias | V · C · E · B | V · C · E · B | V |
| Períodos | V · C · E · B | V | V |
| Registro de actividades diarias | V · C · E · B | V · C · E · B | V · C · E |
| Reportes ciudadanos | V · C · E · B | V · C · E · B | V · C |
| Servicios de la delegación | V · C · E · B | V · C · E · B | V |
| Subtipos de atención social | V · C · E · B | V | — |
| Territorios | V · C · E · B | V · C · E · B | V |
| Tipos de atención social | V · C · E · B | V | — |
| Usuarios | V · C · E · B | V | — |
| Vecinos | V · C · E · B | V · C · E · B | V · C · E |
| Zonas de riesgo | V · C · E · B | V · C · E · B | V |
| Cargos | V · C · E · B | — | — |
| Roles y permisos | V · C · E · B | — | — |
| Configuración de porcentajes (felicitaciones y reclamos) | V · E | — | — |

## 4. Reglas que se aplican además de los permisos

Los permisos de la sección 3 dicen **qué** puede hacer cada perfil. Estas reglas dicen **sobre qué datos**:

1. **Ámbito por delegación.** El Coordinador y el Funcionario solo ven y modifican datos de su propia delegación. Si alguien cambia el número en la dirección para abrir un registro de otra delegación, recibe 403 o 404. La regla está en `tubo_gestionAPP/ambito.py` y la usan la web y la API por igual.
2. **Lo propio del Funcionario.** En «Mis actividades» y «Mi matriz» cada persona ve solo sus registros. Nadie, ni el Administrador, edita la actividad de otro (`registros_propios` en `actividadesAPP/views.py`).
3. **Separación de funciones.** Quien registra una actividad no puede verificarla. Un Coordinador no aprueba sus propios registros.
4. **Registros cerrados.** Una actividad aprobada ya no se puede editar, y un período cerrado ya no se modifica.
5. **Baja lógica.** Nada se borra físicamente desde las pantallas: se da de baja y queda en el historial. Las cuentas de quienes dejan la municipalidad se **desactivan**, y desde ese momento dejan de entrar por la web y por la API.
6. **Misma regla en la web y en la API.** La app SGR Móvil usa la API con el mismo perfil y el mismo ámbito que la web.
7. **Sin Django Admin.** El panel `/admin/` de Django no está publicado. Toda la administración pasa por pantallas que aplican estas reglas.

## 5. Cómo se verifica

| Qué se comprueba | Pruebas automáticas |
|---|---|
| Cada perfil entra solo a sus pantallas | CP-OWASP-001 y 003, CP-API-SEG-001 |
| No se accede a datos de otra delegación cambiando el id (IDOR) | CP-OWASP-004 a 007, CP-API-023 y 024, CP-ASG-005 y 014, CP-AVA-009 y 016 |
| Separación de funciones | CP-OWASP-011 |
| Botones que no corresponden al perfil no aparecen | CP-E4-001 a 003 |
| Escritura prohibida por perfil, ruta por ruta en la API | CP-API-SEG-011 (Funcionario, 23 rutas) y CP-API-SEG-012 (Coordinador, 11 rutas) |
| Campos protegidos al crear (asignación masiva) | CP-API-SEG-013 |
| Cuenta desactivada no entra ni por la web ni por la API | CP-OWASP-023, CP-API-007 |

Las pruebas CP-API-SEG están en la rama `test/eva4-seguridad-api` y entran a `main` con su Pull Request; las demás ya están en `main`. Todas pasan en la batería completa del proyecto:

```
python manage.py test --settings=config.settings_pruebas
```

## 6. Cómo regenerar la tabla de la sección 3

La tabla sale de `ROLES` en `seguridadAPP/roles.py`. Si se agrega un permiso a un perfil, hay que regenerar la tabla y revisar que la sección 2 siga siendo cierta. Los roles se aplican en la base de datos con:

```
python manage.py crear_roles
```
