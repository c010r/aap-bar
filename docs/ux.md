# Revision UX/UI

Este proyecto incluye una revision visual liviana para detectar regresiones comunes en desktop y mobile.

## Preparar datos demo

```powershell
python manage.py crear_datos_demo_ux
```

El comando es idempotente: actualiza registros con prefijo `Demo UX` y no borra datos existentes.

## Levantar servidor

```powershell
python manage.py runserver 127.0.0.1:8000
```

## Ejecutar capturas y auditoria

```powershell
.\scripts\ux_smoke.ps1
```

El script:

- crea una sesion temporal para `admin@restopub.local`;
- captura pantallas publicas y autenticadas en desktop/mobile;
- guarda PNGs en `artifacts/ux-screenshots`;
- verifica overflow horizontal, titulo de pagina y controles demasiado chicos;
- elimina la sesion temporal al finalizar.

Para solo generar capturas sin asserts:

```powershell
.\scripts\ux_smoke.ps1 -SkipAudit
```

## Archivos principales

- `static/css/sistema.css`: sistema visual compartido.
- `static/js/sistema.js`: mejoras progresivas de UI.
- `scripts/ux_smoke.ps1`: runner de capturas y auditoria.
- `scripts/ux_audit.spec.js`: asserts de Playwright.
