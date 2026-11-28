# Verificación de Menú y Compra

## Integración 1.2.0 · Telegram nativo

La integración escucha directamente la entidad `event` del Telegram Bot configurado cuando existen chats autorizados. No requiere descargar un ZIP, importar un blueprint ni crear una automatización. Se mantiene la aplicación **1.1.0**, el mismo bot y la base de datos existente; no se añade ningún receptor polling/webhook.

Se verifica por separado el listener/cola/router con backend real, la compatibilidad del servicio anterior con la misma deduplicación, y un probe aislado de las APIs **reales de Core 2026.11.1** en su imagen oficial. En este último, bot, salud HTTP, entrega Telegram y resolver DNS son fixtures explícitas: no equivale a usar Telegram en la instalación del usuario. Los informes, checks y paquetes pertenecen al commit concreto de [GitHub Actions](https://github.com/JLInF97/menu-compra-ha/actions); su alcance reproducible se detalla en [PRUEBAS.md](PRUEBAS.md).

Vaciar entidad/chats detiene la escucha mediante la recarga de la entrada. La descarga de código no otorga acceso a ningún chat nuevo. Si se mantiene una automatización antigua, puede desactivarse solo la de Menú y Compra: no se elimina ni modifica automáticamente. Durante la transición comparte router y deduplicación con la escucha nativa.

El usuario confirma que **la instalación de la integración 1.1.1 por HACS funciona**. Esto valida ese canal en su equipo, no el nuevo diálogo nativo 1.2.0, que requiere su propia comprobación después de actualizar y reiniciar Core.

## Histórico: integración 1.1.1 · distribución por Marketplace

La aplicación permanece en **1.1.0**. Esta entrega cambia la distribución de la integración, su marca local y las guías; no modifica el runtime de la app ni sus datos. El componente se obtiene como **repositorio personalizado**, no se anuncia como aprobado en el catálogo general. Marketplace lee el mismo formato `hacs.json` de HACS y requiere Core **2026.11.1 o posterior** para esta integración.

La comprobación de entrega distingue tres niveles:

- Validación oficial HACS del repositorio y de sus metadatos, publicada en el workflow de HACS/Marketplace.
- Pruebas locales/CI, backend real, Chromium y archivos extraídos de los ZIP. Las fuentes y el componente distribuido deben coincidir. Las versiones app/componente se comprueban por separado.
- Instalación y descarga desde el Marketplace del Home Assistant del usuario: **no ejecutadas por el agente**. Tampoco se considera validada una entrega Telegram real por capturar sus payloads en una fixture.

Los resultados de cada commit y los informes descargables están en [GitHub Actions](https://github.com/JLInF97/menu-compra-ha/actions). Las notas de [Releases](https://github.com/JLInF97/menu-compra-ha/releases) identifican la ejecución y los artefactos de cada entrega; los recuentos históricos siguientes no se reutilizan como un resultado nuevo. El procedimiento reproducible está en [PRUEBAS.md](PRUEBAS.md).

La aplicación se mantiene en su tienda, el componente se actualiza desde Marketplace y el blueprint opcional se importa por separado. No se necesitan URL ni clave para el enlace normal mediante Supervisor. Actualizar la gestión del componente no requiere borrar una entrada ni recrear una automatización. Consulta [INSTALACION.md](INSTALACION.md).

## Enlace automático1.1.0

La app identifica su hostname mediante Supervisor y anuncia credenciales por su canal autenticado. El flujo normal no exige URL ni clave; se conserva un modo manual avanzado. Primero se actualiza el componente personalizado y se reinicia Core, después se actualiza la app sin borrar datos ni credenciales. Consulta ENLACE_AUTOMATICO.md.

Validación local en Windows: 590 pruebas correctas en Python3.12 y3.14; una prueba de AF_UNIX omitida por plataforma y destinada a Linux CI. 82 comprobaciones Chromium correctas, incluido el enlace automático con Supervisor HTTP fixture y backend/SQLite reales. Los paquetes extraídos también se ejercitan. Ruff, sintaxis y comprobación de rutas pasan. Las fixtures no equivalen a una ejecución real de Core/Supervisor ni a instalación en el HA del usuario; se mantienen separadas de la comprobación manual previa de1.0.0. Los resultados de GitHub están disponibles en Actions y las notas de cada release.

## Histórico de1.0.0 — cierre estable

## Actualización de prepublicación

El usuario confirma que ha realizado las pruebas solicitadas en un Home Assistant de test y todo funciona. No ha probado aarch64. Se trata de una validación manual del usuario, no de ejecución del agente en su equipo. La preparación de pruebas portables y CI está en PRUEBAS.md y PREPUBLICACION.md. Los informes nuevos se generan en build/ y se mantienen separados de los resultados del cierre original descritos a continuación.

## Primera publicación en GitHub

Licencia MIT y repositorio https://github.com/JLInF97/menu-compra-ha. La primera ejecución real de CI (https://github.com/JLInF97/menu-compra-ha/actions/runs/44622830112) completó correctamente los cuatro trabajos: Python3.12/3.14 con 477 pruebas cada uno, navegador y paquetes extraídos, y contenedores Linux amd64/arm64. El smoke verifica salud, denegación de acceso directo/spoofing y persistencia al reiniciar. Arm64 se ejecuta mediante QEMU; sigue pendiente HA en hardware aarch64. Los límites Docker descritos más abajo corresponden al entorno local anterior, no a esta ejecución remota.

## Alcance del cierre original

Consolidación de la interfaz y funciones aceptadas, incluido Telegram semanal de lunes a domingo y fechas DD/MM/YY. Se aplica el icono aprobado AB a la marca de la app, favicon/acceso directo e icon.png/logo.png para Supervisor. No se añaden funcionalidades ni se rediseña la interfaz.

App e integración1.0.0, stage stable. SQLite4 y JSON3 sin cambios. Persisten datos, clave bridge y configuración. La integración1.0.0 admite app0.6.0 y1.0.0 para actualización escalonada; no requiere recrear integración o automatización.

## Evidencia local

- 447 pruebas correctas en Python3.14.9, sin fallos ni omisiones; un aviso de deprecación Starlette/httpx del cliente de pruebas.
- 56 comprobaciones de navegador con backend/SQLite reales: regresión UI, conexión HA/clave y branding bajo proxy Ingress/banner simulado. Sin errores JavaScript. Icono visible y sin deformación en320/390/850/851/1280, imágenes/favicon con rutas relativas y navegación móvil visible. Capturas inspeccionadas.
- Maestro exacto aprobado conservado por SHA256. PNG32/180/192/512, icono tienda128, logo512x160 e ICO16/32/48/64 verificados. Derivados comparados píxel a píxel con el maestro redimensionado.
- Ruff, node --check y sh -n correctos. YAML estable mantiene slug menu_compra, acceso Ingress, /data y backup cold, sin nuevos puertos ni privilegios.
- Cliente/router Telegram probados contra FastAPI/SQLite reales. Solo la entrega Telegram y helpers HA/estado/selector son fixtures expresamente declaradas; schemas probatio0.13.0 reales e interfaces contrastadas con Core2026.11.1. No se suplantan módulos globales de HA.

Evidencias del cierre original en evidencias/1.0.0: pytest.xml, navegador.json, conexion-ha.json, branding.json, ejemplo semanal y capturas. Las nuevas fuentes no incluyen esas evidencias locales históricas; la CI genera sus propios informes y capturas bajo build/. Son datos de prueba, no datos del usuario. El banner es una simulación local, no HA real.

## Archivos

build_release.py comprueba dentro de los ZIP Dockerfile junto a config.yaml, run.sh LF, imágenes PNG/ICO y tamaños, manifiesto de integración y ausencia de claves/bases de datos. Entrega app, integración/blueprint y fuentes con maestro gráfico. verify_release.py extrae los tres, compara integración y fuentes, prueba la app extraída y ejecuta la suite desde las fuentes extraídas. MENU_COMPRA_VERIFY_UI=1 ejecuta los tres scripts de navegador contra el instalador extraído.

## Límites

No se ha ejecutado la imagen Docker: el daemon Docker Desktop no está disponible, comprobado en este cierre. No se ha instalado ni ejecutado Core/Supervisor/Telegram real ni usado credenciales del usuario. Stable identifica la entrega aceptada, no una certificación de ejecución en el dispositivo.

La barra lateral HA usa panel_icon MDI; no se sustituye por PNG ni se modifica su DOM. El favicon de la app no modifica el documento padre de Home Assistant.

Las sesiones Telegram son volátiles; controles de identidad lectura/escritura no son transacciones condicionales. Desactivar la automatización al restaurar JSON y no repetir escrituras inciertas sin consultar el resultado. Se mantienen los límites documentados en HA_TELEGRAM.md.

## Actualización

Hacer copia. Actualizar primero custom_components/menu_compra1.0.0 y reiniciar Core; después sustituir/actualizar app1.0.0 sin desinstalar ni borrar /data. No regenerar claves ni recrear automatizaciones. Recargar recursos/iconos tras actualizar. Instrucciones en CIERRE-1.0.0.md y HA_TELEGRAM.md. Evolutivos futuros separados del cierre.

