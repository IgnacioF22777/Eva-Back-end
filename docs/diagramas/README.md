# Diagramas del SGR

Diagramas de la documentación técnica (EVA 4), actualizados el 11-12-2026
con datos verificados en el servidor.

| Diagrama | Archivo | Qué muestra | Se usa en |
|---|---|---|---|
| Despliegue (vista física) | [`despliegue_aws.svg`](despliegue_aws.svg), [`../DiagramaDespliegueAWS.png`](../DiagramaDespliegueAWS.png) y [`../diagrama_despliegue_aws.puml`](../diagrama_despliegue_aws.puml) | Instancia EC2, puertos, Nginx, Gunicorn, Django, MariaDB, certificados, respaldos y quién se conecta desde afuera | [Guía de instalación](../GUIA_INSTALACION.md) y [plan de mantención](../PLAN_MANTENCION_Y_TRANSFERENCIA.md), sección 2 |
| Secuencia de SGR Móvil | [`secuencia_sgr_movil.svg`](secuencia_sgr_movil.svg) | Inicio de sesión con JWT, paso a la web con `/api/sesion-web/`, descarga de evidencias y renovación del token | Guía, Parte F |
| Flujo de cambios y despliegue | [`flujo_cambios_despliegue.svg`](flujo_cambios_despliegue.svg) | Desde la solicitud hasta el despliegue, la verificación y la vuelta atrás | Plan, sección 6, y guía, Parte C |

## Despliegue en AWS

![Diagrama de despliegue del SGR en AWS](despliegue_aws.svg)

## Inicio de sesión de SGR Móvil

![Secuencia de inicio de sesión de SGR Móvil](secuencia_sgr_movil.svg)

## Flujo de cambios y despliegue

![Flujo de cambios y despliegue del SGR](flujo_cambios_despliegue.svg)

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
(despliegue), 1400×1190 (secuencia) y 1500×920 (flujo).

Cada vez que cambie la arquitectura (versiones, puertos, servicios o
aplicaciones), actualiza el diagrama, su fecha de «Estado verificado» y la
tabla de inventario del plan de mantención.
