# Revisión de seguridad de la API REST · Evaluación 4

**Responsable:** Camilo Villalobos (seguridad) · **Fecha:** 15-12-2026 · **Versión revisada:** `main` en `ff3ab86`

## Qué se revisó

La API del SGR tiene 47 rutas bajo `/api/`. Las usa la aplicación SGR Móvil. Se revisaron tres cosas:

1. **Tokens.** Que solo un token JWT válido, firmado por el servidor y vigente abra la API.
2. **Permisos en cada ruta.** Que cada perfil solo pueda hacer lo que le corresponde, en todas las rutas y no solo en algunas.
3. **Datos que no deben salir.** Que ninguna respuesta entregue claves, hashes, tokens ni datos de otra delegación.

Ya existían pruebas de la API para cada recurso por separado (CP-API-001 a 039, CP-SEG-001 a 009, CP-ASG y CP-AVA). Las pruebas nuevas de `apiAPP/test_seguridad_api_eva4.py` revisan la API completa de una vez. Leen las rutas directamente del enrutador de Django, así que una ruta nueva queda cubierta sin agregarla a mano.

```
python manage.py test apiAPP.test_seguridad_api_eva4 --settings=config.settings_pruebas -v 2
```

## Casos de prueba

| ID | Qué comprueba | OWASP 2021 | Resultado |
|---|---|---|---|
| CP-API-SEG-001 | Las 42 rutas protegidas responden 401 sin token, con GET, POST, PUT, PATCH y DELETE (210 combinaciones) | A01 | Aprobada |
| CP-API-SEG-002 | Un token que no es JWT no abre ninguna ruta | A07 | Aprobada |
| CP-API-SEG-003 | Un JWT sin firma (algoritmo `none`) se rechaza | A02 / A07 | Aprobada |
| CP-API-SEG-004 | Un JWT que dice ser del Administrador, pero está firmado con otra clave, se rechaza | A02 / A07 | Aprobada |
| CP-API-SEG-005 | El token de refresco no sirve como token de acceso | A07 | Aprobada |
| CP-API-SEG-006 | El token de acceso no sirve para renovar tokens | A07 | Aprobada |
| CP-API-SEG-007 | Las respuestas que entregan tokens llevan `Cache-Control: no-store` | A04 | **Falló → corregida** |
| CP-API-SEG-008 | El inicio de sesión responde igual si el usuario no existe y si la clave es incorrecta | A07 | Aprobada |
| CP-API-SEG-009 | `/api/yo/` entrega solo los 8 datos del perfil | A01 | Aprobada |
| CP-API-SEG-010 | Ningún listado, ni siquiera visto por el Administrador, contiene claves, hashes ni tokens | A02 | Aprobada |
| CP-API-SEG-011 | El Funcionario recibe 403 en 23 rutas de escritura de los mantenedores | A01 | Aprobada |
| CP-API-SEG-012 | El Coordinador recibe 403 en 11 rutas de escritura de los mantenedores comunes | A01 | Aprobada |
| CP-API-SEG-013 | Al crear un compromiso no se pueden fijar la delegación, el cumplimiento, el semáforo ni el autor | A04 | Aprobada |
| CP-API-SEG-014 | Un Funcionario no crea reportes en otra delegación, y sí en la suya | A01 | Aprobada |
| CP-API-SEG-015 | Un sitio externo no recibe permiso CORS para leer la API | A05 | Aprobada |

**Resultado:** 15 de 15 pruebas aprobadas después de la corrección. La batería completa pasa: 1.034 pruebas, más las 21 de Selenium cuando hay un navegador disponible.

## Hallazgos

### SEG-API-01 · Los tokens podían quedar guardados en caché (Media, corregido)

- **Qué pasaba.** Las respuestas de `/api/token/` y `/api/token/refresh/` no decían que no se podían guardar. Así, un navegador o un proxy podía dejar los tokens escritos en el disco, por ejemplo en un PC compartido de una delegación. La norma de OAuth 2.0 (RFC 6749, sección 5.1) exige `Cache-Control: no-store` en esas respuestas.
- **Cómo se reproduce.** Pedir un token y mirar las cabeceras: no venía `Cache-Control`.
- **Corrección.** En `apiAPP/views.py`, `SinCacheMixin` agrega `Cache-Control: no-store` y `Pragma: no-cache` a las dos vistas de tokens.
- **Prueba.** CP-API-SEG-007 falla sin la corrección y pasa con ella.

### SEG-API-02 · La documentación de la API es pública (Baja, recomendación)

- **Qué pasa.** `/api/schema/`, `/api/swagger/` y `/api/redoc/` se abren sin iniciar sesión. Muestran las rutas y los campos de la API, pero ningún dato: cualquier consulta real sigue pidiendo un token (CP-API-SEG-001).
- **Por qué no se cambió ahora.** El equipo y la contraparte usan Swagger para probar la API, y la prueba `test_documentacion_swagger_disponible` espera que esté disponible.
- **Recomendación.** En producción, exigir sesión para ver la documentación, o publicarla solo para la red municipal. Es una decisión del equipo con la contraparte.

### Observación · El Funcionario puede crear compromisos

El perfil Administrativo, que en pantalla se llama Funcionario, tiene el permiso `add_compromiso` en `seguridadAPP/roles.py`. Por eso `POST /api/compromisos/` le responde 400 y no 403 cuando faltan datos. Es intencional: el compromiso nace sin delegación, en rojo y a nombre de quien lo creó (CP-API-SEG-013), y solo el Coordinador lo asigna. Si la contraparte espera que el Funcionario no cree compromisos, basta con quitar ese permiso del rol.

## Lo que ya estaba bien

- Las 42 rutas protegidas exigen token; ninguna quedó abierta.
- Los tokens vencen (acceso a los 30 minutos y refresco a las 8 horas), se invalidan al cambiar la contraseña y dejan de servir si la cuenta se desactiva (CP-API-007 y 008).
- La API comparte con la web el bloqueo de 15 minutos tras 5 intentos fallidos (CP-API-005).
- Cada perfil ve y modifica solo lo de su delegación (CP-API-023 y 024, CP-ASG-005 y 014, CP-AVA-009 y 016, CP-API-SEG-011 a 014).
- Los errores responden en JSON sin mostrar detalles internos (CP-SEG-004 a 008).
