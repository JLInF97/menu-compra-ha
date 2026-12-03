# Enlace automático con Home Assistant

> **BETA opt-in: app 1.1.1b1 · integración 1.2.1b1. Pendiente de validación y publicación.** [Procedimiento beta](https://github.com/JLInF97/menu-compra-ha/blob/beta/BETA.md): copia Supervisor + JSON estable, integración beta primero y reinicio de Core; después nueva app marcada Beta desde `https://github.com/JLInF97/menu-compra-ha#beta` y restauración de una **copia** JSON solo en ella.
>
> El sufijo `#beta` crea otra identidad Supervisor: `/data`, base, origen, clave bridge y entrada propios, **sin URL/clave manuales en el flujo normal**. No reutilices el origen ni la clave estable ni fuerces su entrada a apuntar a Beta. La integración beta actualiza el **único dominio Core** y afecta a ambas entradas: no es un segundo componente aislado. **Beta sin chats**; nunca la misma entidad de bot/chats activos en ambas entradas. Pausa solo Telegram estable desde opciones o usa otro chat de prueba. No hay DB compartida, sincronización ni migración por el cambio visible a «Marca»; se conservan claves `supermarket*`.
>
> Para salir, exporta Beta si quieres conservar cambios y detén la app Beta antes de reactivar chats estables. Instala explícitamente la última integración estable y reinicia Core: apagar Pre-release no hace downgrade ni rollback de datos. No cambies Core a beta ni borres entradas, datos o automatizaciones para cambiar de canal.

**Referencia estable para los pasos siguientes: app 1.1.0 · integración 1.2.0 · Core 2026.11.1 o posterior.**

En Home Assistant OS con Supervisor, **no tienes que escribir una URL ni copiar una clave** para conectar Menú y Compra. La app anuncia su identidad real y el componente personalizado crea o actualiza la entrada. Menú, compra y catálogo permanecen en una única base de datos de la app; la integración no crea otra copia.

[Instalación y actualización](https://github.com/JLInF97/menu-compra-ha/blob/main/INSTALACION.md) · [Telegram y acciones](HA_TELEGRAM.md) · [Guía de uso](https://github.com/JLInF97/menu-compra-ha/blob/main/menu_compra/DOCS.md) · [Releases](https://github.com/JLInF97/menu-compra-ha/releases) · [Licencia MIT](LICENSE).

## Instalación nueva

1. Instala e inicia la **app 1.1.0** desde la **tienda de aplicaciones**, añadiendo `https://github.com/JLInF97/menu-compra-ha` a sus repositorios.
2. En **Ajustes → Marketplace → Añadir desde enlace** (*Add from link*), añade la misma URL como repositorio personalizado, tipo **Integración** si se solicita, e instala la **integración 1.2.0**. [Abrir este repositorio en Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=JLInF97&repository=menu-compra-ha&category=integration). No instales el HACS antiguo en Core 2026.11.
3. **Reinicia Home Assistant Core**, no solo la app. Marketplace instala el componente en `custom_components/menu_compra`; no descarga la app. Telegram nativo viene dentro del componente, sin ZIP, blueprint ni automatización. La app no escribe código en `/config`.
4. Ve a **Ajustes → Dispositivos y servicios**. Con una sola app descubierta, la entrada **Menú y Compra** se crea automáticamente sin campos de URL/contraseña. **Añadir integración → Menú y Compra** también consulta los descubrimientos. Con varias instalaciones debes elegir: no se toma una al azar ni se sustituye una entrada que apunta a otra app en silencio.
5. Comprueba una lectura, como `menu_compra.get_shopping`, seleccionando el `config_entry_id` de Menú y Compra. Ver la entrada y consultar sus datos es una comprobación distinta de ver `announced` en la app.

[Pasos completos, conexión GitHub y alternativa ZIP](https://github.com/JLInF97/menu-compra-ha/blob/main/INSTALACION.md#instalación-nueva). Es un proyecto comunitario añadido por URL, no una afirmación de inclusión ni aprobación en el catálogo global.

Una app **nueva bajo Supervisor** activa la conexión y genera su clave persistente al iniciar; no necesitas verla. Ingress sigue funcionando si desactivas el bridge. No publiques el puerto 8099 ni actives red del anfitrión o permisos ampliados de API.

### Telegram sigue necesitando autorización

El descubrimiento enlaza la app; **no autoriza chats ni grupos**. En las opciones de la entrada selecciona la entidad **`event.…`** de tu integración Telegram Bot existente y configura explícitamente sus chats permitidos. Una lista vacía mantiene Telegram desactivado; Telegram Bot de HA también debe permitir esos chats.

Abre **Menú y Compra → Configurar → Telegram**, selecciona entidad y chats y guarda: la escucha nativa se activa automáticamente. No hay otro bot, receptor, polling ni token Telegram que copiar, ni ZIP, blueprint o automatización que instalar. Autorizar un grupo permite comandos a todos sus miembros; los botones mantienen sus restricciones de actor/chat/bot/tema. [Comandos y seguridad](HA_TELEGRAM.md).

Al actualizar a **1.2.0**, una entidad y chats ya autorizados se conservan y la escucha arranca sin más autorizaciones. Recomendamos desactivar **solo la antigua automatización Telegram de Menú y Compra**, no otras del bot. El blueprint histórico y `menu_compra.telegram_update` se conservan por compatibilidad con 1.1.x; comparten router, nonces y deduplicación con la escucha nativa para evitar doble escritura o respuesta dentro de sus límites volátiles. No se borra ni modifica automáticamente ninguna automatización.

## Actualizar desde 1.0.0

Haz copia JSON y copia completa de HA. El orden es **integración 1.2.0 → reinicio de Core → misma app 1.1.0**. No desinstales, no cambies el slug ni borres `/data`, la clave, la entrada o la automatización. La integración admite backends 0.6.0/1.0.0/1.1.0 durante la transición.

Para la misma app se conservan ID de entrada, entidad Telegram, chats/opciones y estado del bridge. **`enabled: false` sigue desactivado**: pulsa **Activar** solo si quieres enlazar, sin introducir URL ni clave. Una entrada manual cuyo origen coincide puede adoptarse; otra instalación necesita resolver la selección/conflicto explícitamente.

**Si ya tienes app 1.1.0**, actualiza solo la integración a 1.2.0 y reinicia Core; no hay actualización de app necesaria para este cambio. Una instalación manual del componente puede pasar a gestión por Marketplace en el mismo dominio `menu_compra`, **sin borrar primero la carpeta, `.storage`, la entrada ni los datos**.

[Actualización detallada](https://github.com/JLInF97/menu-compra-ha/blob/main/INSTALACION.md#actualizar) · [Adoptar una copia manual](https://github.com/JLInF97/menu-compra-ha/blob/main/INSTALACION.md#adoptar-una-integración-copiada-manualmente).

## Estados y diagnóstico

En **Datos y ajustes → Conectar con Home Assistant** se muestra el estado de enlace automático. El estado no contiene la clave.

| Estado (`discovery_state`) | Significado y siguiente comprobación |
| --- | --- |
| `unavailable` | No está disponible el canal de descubrimiento Supervisor, por ejemplo fuera de él. En HA OS revisa el arranque y registros; fuera de Supervisor usa solo el modo manual avanzado si lo necesitas. No hay un hostname de sustitución fijo. |
| `pending` | El anuncio está pendiente. Comprueba que la app y Supervisor estén disponibles y deja actuar el siguiente reintento. |
| `announced` | **Supervisor aceptó el anuncio**. No confirma que Core haya instalado, creado o cargado la integración: comprueba la integración 1.2.0, reinicio de Core, la entrada y una lectura real. |
| `error` | Falló un intento de descubrimiento. Revisa disponibilidad de Supervisor/app/Core y los registros sin compartir secretos. Se reintenta por intervalo. |
| `disabled` | La conexión está desactivada. Se conserva así al reiniciar/actualizar. Pulsa Activar solo si quieres habilitarla. |

**Core apagado, componente ausente o servidor no disponible:** instala/actualiza el componente, reinicia Core y arranca la app. El proceso de descubrimiento reintenta de forma acotada por intervalo, sin bloquear la interfaz, sin rotar la clave y sin prometer que Core haya terminado. También puedes abrir Añadir integración para consultar descubrimientos. No se garantiza enlace inmediato ni un plazo de recuperación.

**Varias apps o datos inesperados:** comprueba qué instalación has abierto por Ingress y cuál está enlazada. No confundas la app local con la del repositorio; sus datos no se unen. No elijas la primera arbitrariamente.

**Telegram no responde:** comprueba entidad de eventos, chats en ambas integraciones, integración 1.2.0 cargada tras reiniciar Core y registros. No necesitas una automatización. Esto no se resuelve cambiando la URL. Prueba un comando de lectura nuevo, como `/menuc`, después de guardar las opciones.

**Error tras una escritura:** no repitas a ciegas; consulta `/compra` o `/menu`. Los reintentos de descubrimiento no son reintentos de escrituras: las acciones de modificación no se reenvían automáticamente y podrían haberse completado aunque se pierda la respuesta.

### Desactivar o rotar

- **Desactivar** corta nuevas llamadas de máquina y retira el anuncio, sin apagar Ingress. Conserva la clave y no se revierte por reiniciar. **Activar** vuelve a anunciar sin campos de conexión.
- **Regenerar clave** requiere confirmar e invalida la anterior inmediatamente. En una entrada gestionada de la misma app se reanuncia y actualiza automáticamente; comprueba la disponibilidad antes de ejecutar acciones. Solo el modo manual avanzado requiere actualizar la clave a mano.
- La clave se guarda en **`/data/ha_bridge.json`** y el journal privado del anuncio en **`/data/ha_discovery.json`**, fuera del JSON de datos y de los paquetes públicos. Una copia completa de Supervisor y la configuración HA sí pueden contenerla: trátalas como secretos. Restaurar JSON de menú/productos no cambia la conexión; restaurar una copia completa antigua puede recuperar una clave antigua.

## Migrar de local a repositorio

La app local y la app del repositorio son **instalaciones distintas**, con identificadores, **dos `/data`**, bases y claves independientes. Marketplace solo gestiona el componente HA: no traslada la app ni sus datos. Puedes mantener y actualizar la app local.

Para cambiar, conserva el origen y las copias, exporta/restaura JSON en el destino (reemplaza, no mezcla) y elige explícitamente qué instalación enlazar. Antes, guarda aparte la entidad y los IDs de chats (no son secretos) y vacía los campos de **Configurar → Telegram** para desactivar la escucha; evita escrituras concurrentes. El JSON no transfiere credenciales ni opciones Telegram. Comprueba menú, compra, catálogo, precios y la entrada de destino antes de volver a seleccionar entidad y chats. La comparación de identidad y la escritura no son atómicas; no confíes solo en botones antiguos para proteger una restauración.

[Procedimiento completo de migración](https://github.com/JLInF97/menu-compra-ha/blob/main/INSTALACION.md#migrar-de-app-local-a-app-del-repositorio). No borres una entrada ni una automatización para forzar descubrimiento; resuelve primero el conflicto de identidad.

## Arquitectura y configuración manual avanzada

Este apartado es técnico; **no es una lista de campos que rellenar al instalar en HA OS**. El contrato técnico se describe en este apartado, con Supervisor estable **2026.11.0** y Core **2026.11.1** como referencias de implementación, no como evidencia de una prueba real.

- La app espera a que su listener HTTP esté listo antes del primer anuncio, para no iniciar el health de Core antes de poder atenderlo.
- La app consulta **`GET /addons/self/info`** para obtener su `hostname` y slug reales. El origen interno utiliza esa identidad y el puerto interno 8099. No se calcula con un hash del repositorio, no se toma de la URL del navegador y no se fija un host válido para todas las instalaciones.
- Anuncia **`POST /discovery`** con `service: menu_compra` y `config` que contiene `base_url`, `api_key` y `protocol_version: 1`. El secreto circula solo por el canal autenticado Supervisor/Core, no en el estado de la UI, URLs, logs ni formularios normales.
- Se prefiere **`SUPERVISOR_SOCKET`** (HTTP por socket Unix); **`SUPERVISOR_TOKEN`** hacia el destino fijo `http://supervisor` es compatibilidad. No se siguen redirecciones. Estas rutas de identidad/descubrimiento están permitidas a la app sin ampliar `hassio_api`/`homeassistant_api`. No cambia `host_network`, Ingress ni los puertos.
- Core recibe el descubrimiento autenticado por Supervisor, valida servicio, identidad de instalación, protocolo, origen y clave, y comprueba `/bridge/v1/health` antes de crear/actualizar la entrada. Un anuncio aceptado no demuestra que esas comprobaciones hayan terminado. Reauth/reconfiguración de la misma app gestionada recupera las credenciales de Supervisor, no exige copiarlas.

**Docker sin Supervisor, desarrollo o migraciones especiales:** abre **Configuración manual avanzada** en la app y la opción avanzada de la integración cuando proceda. Usa el origen HTTP/HTTPS real accesible desde Core, con su puerto, sin rutas, parámetros, fragmentos ni credenciales en la URL. Introduce solo ahí la clave bridge de la instalación correcta. No copies un hostname de ejemplo, no uses la URL de Ingress y no expongas el bridge a Internet. En opciones manuales, una contraseña vacía conserva la clave; nunca se precarga.

El modo de desarrollo `MENU_COMPRA_DEV=1` elimina la restricción web de Ingress y **no es una solución para HA OS ni para exponer el servicio a la red**. Mantén las protecciones de producción, CSRF, autenticación Bearer y rechazo de redirects.

## Alcance de la validación

[PRUEBAS.md](https://github.com/JLInF97/menu-compra-ha/blob/main/PRUEBAS.md) describe el procedimiento reproducible; [VERIFICACION.md](https://github.com/JLInF97/menu-compra-ha/blob/main/VERIFICACION.md) recoge las evidencias y sus límites. La [CI de 1.1.0](https://github.com/JLInF97/menu-compra-ha/actions/runs/45472915668) es histórica: no se presenta como CI nueva de la integración 1.2.0 ni como certificación de despliegue real. Cada entrega debe aportar sus resultados propios; las entregas 1.0.0 permanecen inmutables.

Las fixtures y helpers de esquemas no ejecutan un runtime real de Core/Supervisor. El enlace automático, conservación de entrada/opciones, conflictos entre apps y bot deben comprobarse en una instalación real; la confirmación histórica del usuario sobre 1.0.0 no valida esos cambios. Hardware aarch64 es una comprobación separada: Docker arm64 bajo QEMU no la sustituye.
