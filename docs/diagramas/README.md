# Diagramas del SGR

Diagramas de la documentación técnica (EVA 4), actualizados el 17-12-2026
con datos verificados en el servidor y en el código de `main` (e596eaf; en el
servidor está 71615e2, desplegado el 16-12-2026).

| Diagrama | Archivo | Qué muestra | Se usa en |
|---|---|---|---|
| Despliegue (vista física) | [`despliegue_aws.svg`](despliegue_aws.svg), [`../DiagramaDespliegueAWS.png`](../DiagramaDespliegueAWS.png) y [`../diagrama_despliegue_aws.puml`](../diagrama_despliegue_aws.puml) | Instancia EC2, puertos, Nginx, Gunicorn, Django, MariaDB, certificados, respaldos y quién se conecta desde afuera | [Guía de instalación](../GUIA_INSTALACION.md) y [plan de mantención](../PLAN_MANTENCION_Y_TRANSFERENCIA.md), sección 2 |
| Secuencia de SGR Móvil | [`secuencia_sgr_movil.svg`](secuencia_sgr_movil.svg) | Inicio de sesión con JWT, paso a la web con `/api/sesion-web/`, descarga de evidencias y renovación del token | Guía, Parte F |
| Flujo de cambios y despliegue | [`flujo_cambios_despliegue.svg`](flujo_cambios_despliegue.svg) | Desde la solicitud hasta el despliegue, la verificación y la vuelta atrás | Plan, sección 6, y guía, Parte C |
| Arquitectura lógica (vista por capas) | [`arquitectura_logica.svg`](arquitectura_logica.svg) | Clientes, interfaz web y API, las 16 aplicaciones agrupadas por dominio, reglas transversales, datos y la cadena de calidad (GitHub, Actions, servidor, respaldos y monitoreo) | Plan, sección 2, y guía, introducción |
| Modelo de datos principal | [`modelo_datos_nucleo.svg`](modelo_datos_nucleo.svg) | Tablas de la matriz SGR (períodos, metas, asignaciones, registro diario, ausencias, felicitaciones y reclamos) y del tubo de compromisos (T1 y T2), con lo agregado en la EVA 4 en naranjo | Plan, sección 12 (transferencia) |

## Despliegue en AWS

![Diagrama de despliegue del SGR en AWS](despliegue_aws.svg)

## Inicio de sesión de SGR Móvil

![Secuencia de inicio de sesión de SGR Móvil](secuencia_sgr_movil.svg)

## Flujo de cambios y despliegue

![Flujo de cambios y despliegue del SGR](flujo_cambios_despliegue.svg)

## Arquitectura lógica

Complementa al diagrama de despliegue: aquel muestra dónde corre cada
parte y este, cómo se reparte el código. Las flechas van de quien usa a
quien es usado.

![Arquitectura lógica del SGR por capas](arquitectura_logica.svg)

## Modelo de datos principal

Solo las tablas de la matriz SGR y del tubo de compromisos; el resto de
las aplicaciones (territorio, emergencias, reportes, regalos) está en sus
`models.py`. En naranjo, los campos y tablas que agregó la EVA 4 para la
auditoría (quién cargó, corrigió o editó).

![Modelo de datos principal del SGR](modelo_datos_nucleo.svg)

## Cómo actualizarlos

Los SVG se generan con [`generar_diagramas.py`](generar_diagramas.py), sin
librerías externas:

```bash
python docs/diagramas/generar_diagramas.py
```

Para exportar un diagrama a PNG (por ejemplo, para el informe) en Windows,
con el navegador Edge que trae el sistema:

```powershell
& "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" --headless=new --hide-scrollbars `
  --force-device-scale-factor=1.5 --window-size=1640,1060 `
  --screenshot="$PWD\docs\DiagramaDespliegueAWS.png" "file:///$PWD/docs/diagramas/despliegue_aws.svg"
```

El tamaño de `--window-size` es el `width` y `height` del SVG: 1640×1060
(despliegue), 1400×1190 (secuencia), 1500×920 (flujo), 1500×1060
(arquitectura) y 1620×980 (modelo de datos).

Cada vez que cambie la arquitectura (versiones, puertos, servicios o
aplicaciones), actualiza el diagrama, su fecha de «Estado verificado» y la
tabla de inventario del plan de mantención. Si una migración agrega o quita
tablas de la matriz o del tubo, actualiza también el modelo de datos.
