# Menú y Compra · Home Assistant y Telegram

> **BETA opt-in en esta rama: integración 1.2.1b1 · app 1.1.1b1. Pendiente de validación y publicación.** Sigue [BETA.md](https://github.com/JLInF97/menu-compra-ha/blob/beta/BETA.md): copia Supervisor + JSON estable → integración beta primero → reinicio de Core → nueva app marcada Beta desde `https://github.com/JLInF97/menu-compra-ha#beta` → restaurar una copia JSON solo en Beta. No cambies Core al canal beta.
>
> **Beta SIN chats por defecto. No asignes la misma entidad de bot y los mismos chats a las entradas estable y Beta simultáneamente:** ambas podrían escribir. Pausa solo Telegram de la entrada estable desde **Configurar → Telegram** (guarda sus opciones y vacía campos), o usa otro chat de prueba. No borres automatizaciones ajenas ni confíes en la deduplicación entre entradas. Beta tiene bridge, origen, clave, `/data` y entrada propios; la integración beta actualiza el único dominio Core y afecta también a la entrada estable. Para volver, exporta Beta si quieres guardar cambios, detén Beta antes de reactivar chats estables e instala explícitamente la integración estable + reinicio. Apagar Pre-release no hace downgrade ni sincroniza/revierte datos.

**Referencia estable para los pasos siguientes: integración 1.2.0 · app 1.1.0 · Home Assistant Core 2026.11.1 o posterior.** Los comandos y precauciones son comunes a ambos canales; el campo cambia solo su nombre visible a «Marca», conservando las claves `supermarket*` sin migración. La integración beta añade además entradas separadas por origen para que las dos apps puedan coexistir sin sustituir sus conexiones.

Telegram es **opcional**. Esta integración reutiliza tu **Telegram Bot de Home Assistant existente**: no crea otro bot, no añade un segundo receptor/polling y no necesita que copies su token. La app y su única base de datos siguen funcionando por Ingress aunque desactives esta conexión.

## 1. Instalar o actualizar las dos piezas

La [guía de instalación](https://github.com/JLInF97/menu-compra-ha/blob/main/INSTALACION.md) centraliza los pasos completos:

- **Nueva instalación:** app **1.1.0** desde la **tienda de aplicaciones** → integración **1.2.0** desde **Ajustes → Marketplace**, repositorio personalizado `https://github.com/JLInF97/menu-compra-ha`, tipo **Integración** → **reinicio de Core**.
- **App 1.1.0 ya instalada:** solo actualiza la integración a **1.2.0** y reinicia Core; no necesitas actualizar la app.
- **Desde 1.0.0:** copia de seguridad → integración **1.2.0** → reinicio de Core → actualización de **la misma app** a **1.1.0**. Mantén datos, clave, entrada y automatización.
- **Componente copiado manualmente:** puedes adoptarlo con Marketplace en el mismo dominio `menu_compra`, sin borrar primero la carpeta, la entrada, `.storage`, la base ni las automatizaciones. [Adopción paso a paso](https://github.com/JLInF97/menu-compra-ha/blob/main/INSTALACION.md#adoptar-una-integración-copiada-manualmente).
- **Alternativa ZIP:** app `menu-compra-ha-1.1.0-instalar.zip`; integración `menu-compra-ha-1.2.0-integracion.zip`. Consulta disponibilidad en [Releases](https://github.com/JLInF97/menu-compra-ha/releases).

Core 2026.11 incorpora Marketplace, sucesor de HACS: no instales el HACS antiguo. El repositorio se añade por URL; no se afirma presencia ni aprobación en el catálogo global. **Marketplace instala solo `custom_components/menu_compra`: no descarga la app.** La escucha Telegram nativa viene con la integración **1.2.0**: no necesitas ZIP, blueprint ni automatización. La app tampoco instala el componente por sí sola.

No cambies de app local a app del repositorio como si fuera una actualización: tienen identificadores y **dos `/data` separados**. [Migración explícita de datos](https://github.com/JLInF97/menu-compra-ha/blob/main/INSTALACION.md#migrar-de-app-local-a-app-del-repositorio).

El enlace normal bajo Supervisor es automático, **sin URL ni clave que rellenar**. Una app nueva activa la conexión al arrancar; una actualización conserva la clave y su estado, incluido `enabled: false`. Si quieres habilitarla, pulsa **Activar** en Datos y ajustes. Para la misma instalación se conservan ID de entrada, entidad Telegram, chats y opciones; otra instalación requiere resolver la selección/conflicto, nunca se sustituye en silencio.

No publiques el puerto 8099, no actives `host_network` ni permisos ampliados `hassio_api`/`homeassistant_api`, y no uses la URL de Ingress como origen. Supervisor entrega la identidad y el descubrimiento por su canal autenticado; la clave bridge no es el token Telegram ni una clave de HA. [Detalles del enlace automático](https://github.com/JLInF97/menu-compra-ha/blob/main/ENLACE_AUTOMATICO.md).

`/menu` muestra por defecto la semana actual completa de lunes a domingo. Cada día tiene encabezado, fecha **DD/MM/YY**, guiones y Comida/Cena, también con huecos vacíos. Semana anterior / Semana siguiente / Semana actual navegan por semanas; si se supera el límite de Telegram se divide la lectura en varios mensajes sin omitir platos. **Gestionar platos** abre aparte la edición y el borrado, sin ensuciar la vista semanal.

## 2. Comprobar la entrada automática y configurar Telegram

Después del reinicio, con la app activa, ve a **Ajustes → Dispositivos y servicios** y comprueba la entrada **Menú y Compra**. Con una sola app descubierta, la entrada se crea automáticamente sin campos de URL/contraseña; si abres **Añadir integración → Menú y Compra**, también se consultan los descubrimientos. Con varias apps debes elegir la instalación; no se selecciona una arbitrariamente ni se cambia una entrada a otra app sin decisión explícita.

Abre **Menú y Compra → Configurar → Telegram** en la entrada para autorizar Telegram explícitamente:

- **Entidad de eventos Telegram**: opcional. Selecciona `event.…` de tu integración Telegram Bot existente, no una entidad notify.
- **Chats permitidos**: IDs numéricos separados por comas. **Vacío desactiva Telegram**, aunque hayas seleccionado una entidad. Por ejemplo, `123456789, -1001234567890` son IDs de ejemplo, no valores que debas copiar.

La referencia estable **1.2.0 admite una entrada** Menú y Compra. En la **beta 1.2.1b1**, la app Beta usa **su propia entrada**, sin sustituir la estable; las acciones exigen `config_entry_id` explícito para elegir el destino. El descubrimiento no autoriza grupos ni chats y conserva las opciones Telegram existentes. Al guardar entidad y chats se activa automáticamente la escucha nativa; no hay campos nuevos ni otra autorización del bot. Si ya estaban autorizados en 1.1.x, se conservan y la escucha empieza tras actualizar y reiniciar Core, sin reimportar nada. Para apagar Telegram, vacía los chats y/o elimina la entidad; con ambos campos vacíos queda desactivado. No hay sensores ni sondeo periódico de los datos: las consultas leen el backend al pedirlas. La actualización automática de host/credenciales de la misma app conserva el ID; **Reconfigurar/reauth** de una entrada gestionada obtiene la clave de Supervisor sin pedirte que la escribas.

El estado `announced` en la app significa solo **anuncio aceptado por Supervisor**, no confirma que Core haya creado/cargado la entrada. Si Core está apagado o falta el componente, hay reintentos por intervalo, sin bloquear Ingress ni rotar la clave. Instala/actualiza el componente, reinicia Core y comprueba la entrada; no intentes solucionarlo pegando una URL fija.

### Configuración manual avanzada (no necesaria en HA OS)

Solo para Docker sin Supervisor, desarrollo o migraciones especiales: abre **Configuración manual avanzada**. Usa el origen HTTP/HTTPS real accesible desde Core, sin ruta, parámetros, credenciales ni fragmentos, y la clave bridge de esa instalación. No uses una URL de Ingress ni copies un hostname de otra app. Los detalles de identidad y transporte están en [la guía avanzada](https://github.com/JLInF97/menu-compra-ha/blob/main/ENLACE_AUTOMATICO.md#arquitectura-y-configuración-manual-avanzada). En el modo manual, una contraseña vacía en opciones conserva la clave anterior; no se precarga ni debe aparecer en capturas.

### Chats y grupos

Obtén el `chat_id` desde un evento recibido por la entidad Telegram en Herramientas para desarrolladores → Estados, o desde la configuración existente del bot. No confundas `user_id` con `chat_id`:

- En chat privado suelen coincidir.
- Los grupos/supergrupos usan normalmente IDs **negativos** y deben añadirse tal cual.
- La integración **Telegram Bot** también debe permitir ese chat en su propia configuración.
- Permitir un grupo permite iniciar comandos a **todos sus miembros**. No es una lista de usuarios autorizados. Los botones sí quedan ligados a la persona que abrió el panel, al chat, al bot y al tema. Si el grupo no es de confianza, usa chat privado.
- En grupos puedes escribir `/menuc@NombreDeTuBot`. Un sufijo dirigido a otro bot se ignora.
- En temas de supergrupos, se conserva `message_thread_id`, también al pulsar un botón.

## 3. Escucha nativa: sin automatización

Una vez guardada la entidad y la lista de chats, envía `/menuc` a tu bot existente. **No importes un blueprint ni crees una automatización** para 1.2.0. Al actualizar desde 1.1.x, recomendamos desactivar **solo tu antigua automatización Telegram de Menú y Compra**. No desactives las demás automatizaciones del bot: pueden seguir atendiendo sus otros comandos. No se borran ni modifican automatizaciones ajenas automáticamente.

La integración se suscribe a los cambios de estado de la entidad `event.…`, cuyo estado es un timestamp; no crea otro receptor de Telegram ni usa los antiguos triggers de bus `telegram_command`/`telegram_callback`. Exige un estado anterior existente, un timestamp nuevo y `event_type` command/callback. Tras `unknown`/`unavailable`, usa el `last_updated` fiable del estado anterior para aceptar el primer comando reciente, sin reproducir un evento restaurado anterior a él. Descarta la creación inicial sin estado previo, restauraciones, eventos de texto, envíos del bot y cambios de atributos sin timestamp nuevo.

Copia un snapshot de cada cambio antes de procesarlo para no releer atributos de un evento posterior. La cola admite hasta **64 eventos pendientes**; si se llena descarta el entrante sin reintento. No es un historial persistente ni garantiza entrega durante reinicios o sobrecarga. Al vaciar entidad/chats, recargar o descargar la entrada se detiene la escucha y se limpian sus tareas pendientes; una escritura ya enviada podría haberse completado. Consulta los datos antes de repetirla.

Se validan entidad, timestamp reciente, registro de entidades Telegram, bot y chat. El destino de respuesta se deriva de `entity_registry.config_entry_id`: se envían explícitamente el bot, el chat y, cuando corresponde, el tema; nunca se elige el primero por defecto. La escucha nativa y la acción legacy `menu_compra.telegram_update` usan **el mismo router, nonces y deduplicación** para evitar doble escritura o respuesta cuando reciben el mismo update. Es una protección volátil, no una garantía exactamente-una-vez entre reinicios ni una protección contra otras automatizaciones que escriban por su cuenta.

El blueprint y `telegram_update` quedan **solo por compatibilidad con 1.1.x**; su ruta Git se conserva. Consulta el [anexo histórico](#anexo-opcional-histórico-blueprint-11x) únicamente si mantienes ese flujo. **No conectes `telegram_update` a un webhook público**. Los usuarios con permiso para ejecutar acciones HA ya pueden ejecutar las acciones de compra/menú: no es una frontera de permisos entre administradores HA.

Otras automatizaciones del bot pueden seguir activas para comandos distintos. Si ya tienes otra que maneje `/menu` o `/compra`, decide cuál debe atenderlos para no obtener dos respuestas. Esta integración ignora comandos ajenos y callbacks sin prefijo `mc:`.

## 4. Comandos y botones

| Comando | Efecto |
| --- | --- |
| `/menuc`, `/ayudamenu` | Ayuda y panel con compra/menú |
| `/compra` | Lista paginada con marcar/desmarcar, −1, +1 y quitar |
| `/comprar leche` | Añade cantidad 1; si no existe crea producto genérico con precio 0 |
| `/comprar 2,5 leche` | Añade cantidad 2,5; también admite punto decimal |
| `/menu`, `/menu semana`, `/menu hoy` | Semana actual completa, de lunes a domingo |
| `/menu 16/11/26`, `/menu mañana` | Semana que contiene la fecha elegida |
| `/plato hoy comida Sopa y pan` | Añade **un plato** sin dividir «y», sin sustituir otros |
| `/plato 16/11/26 cena Tortilla` | Añade un plato en la fecha y franja indicadas |
| `/editarplato 12 Crema de verduras` | Muestra el plato actual y pide confirmar el cambio |
| `/quitarplato 12` | Pide confirmar antes de quitar solo ese ID |

Los IDs se ven en `/compra` y en **Gestionar platos** del menú. Las fechas visibles son DD/MM/YY; los comandos admiten ese formato (YY se interpreta como 2000–2099) y conservan ISO por compatibilidad. Las fechas relativas usan la fecha local de HA. `comida` equivale a `lunch`, `cena` a `dinner`; se admiten varios platos por franja. Editar/añadir desde el panel muestra el comando que debes enviar: no existe una conversación ilimitada que capture otros mensajes del bot.

**Ambigüedad:** si hay productos coincidentes en varias marcas, no se añade nada y aparecen botones de selección por ID y marca. Hay páginas si hay más opciones. Nunca se elige una marca arbitraria. El catálogo se administra en la app, no desde Telegram.

**Confirmaciones:** Quitar, Limpiar comprados y Vaciar compra siempre requieren pulsar un segundo botón de confirmación. Vaciar/limpiar solo elimina líneas de compra; conserva catálogo, historial y menú. Los botones de marcado fijan `checked=true/false`, no alternan a ciegas. −1 no elimina una línea al llegar al mínimo: el backend devuelve un error.

**Botones temporales:** prefijo `mc:` y nonce opaco de 19 bytes, sin IDs ni instrucciones manipulables en el callback. Caducan en **10 minutos** y son de **un solo uso**, incluso navegación; abre el panel de nuevo para refrescarlo. La integración conserva como máximo 4096 botones y 4096 IDs de updates (deduplicación de 1 hora). Los protege con un lock, consume el nonce antes de escribir y rechaza otro actor/chat/bot/tema. Se comprueba la identidad actual de filas/productos/platos antes de mutar; si la comparación detecta contenido distinto tras reutilizar IDs en un JSON restaurado, se rechaza el botón antiguo. Esto no elimina la carrera entre comprobar y escribir descrita abajo. Una confirmación de vaciado se invalida si cambia el conjunto, estado o cantidad de sus líneas.

La deduplicación y sesiones son **volátiles**, no una segunda base de datos: se pierden al recargar/reiniciar HA. No garantizan exactamente-una-vez entre reinicios, tras agotar el caché o fuera del TTL. El backend no ofrece revisión condicional/transacción entre lectura de identidad y escritura: para restaurar JSON, guarda aparte la entidad y los IDs de chats (son opciones, no secretos) y vacía los campos de **Configurar → Telegram** para desactivar la escucha. Espera a que termine cualquier acción en curso y evita otras escrituras. Comprueba los datos antes de reactivar seleccionando entidad y chats; abre un panel nuevo. Si conservas una automatización legacy, mantenla desactivada también. Un registro restaurado idéntico no puede distinguirse de su versión anterior solo por sus campos.

Los mensajes se envían con `parse_mode: plain_text` y sin vista previa web; HTML y Markdown de los nombres se muestran literalmente, sin interpretarlos. Se eliminan controles/bidi y se parten a un máximo conservador de 4000 unidades UTF-16 (por debajo de 4096). Los teclados son arrays de pares `[etiqueta, callback]`, no cadenas separadas por comas.

## 5. Acciones sin Telegram

Todas están bajo el dominio `menu_compra`, con selectors, schemas y respuesta opcional. Selecciona siempre la entrada Menú y Compra; su `config_entry_id` no es el de Telegram. En Herramientas para desarrolladores → Acciones usa primero una consulta:

```yaml
action: menu_compra.get_shopping
data:
  config_entry_id: ID_DE_TU_ENTRADA_MENU_COMPRA
```

Ejemplo en un script con respuesta:

```yaml
sequence:
  - action: menu_compra.get_menu
    data:
      config_entry_id: ID_DE_TU_ENTRADA_MENU_COMPRA
      week: "2026-11-16"
    response_variable: mi_menu
```

| Acción | Campos específicos |
| --- | --- |
| `get_shopping` | Ninguno |
| `get_menu` | `week` (fecha ISO dentro de la semana) |
| `get_products` | `name` opcional; vacío devuelve catálogo |
| `add_shopping` | `name`, `quantity` opcional, `product_id` opcional, `price_cents` opcional |
| `update_shopping` | `item_id`, `quantity` y/o `checked` |
| `adjust_shopping` | `item_id`, `delta` −1 o 1 |
| `remove_shopping` | `item_id`, **`confirm: true`** |
| `clear_shopping` | `checked_only` booleano, **`confirm: true`** |
| `add_menu` | `date`, `slot` (`lunch`/`dinner`), `text` |
| `update_menu` | `entry_id`, `date`, `slot`, `text` |
| `remove_menu` | `entry_id`, **`confirm: true`** |
| `add_menu_batch` | `date`, `slot`, `texts` (lista de 1–20 textos) |
| `duplicate_week` | `week` de origen, **`confirm: true`**; destino semana siguiente |

Las respuestas mantienen los objetos del backend. Cuando el backend devuelve una lista, se envuelve como `result`. `add_shopping` ambiguo devuelve **`status: choose`, `written: false`, `matches`**: no se ha escrito. Debes elegir un producto y volver a llamar con su `product_id`; no uses el primer candidato automáticamente. Los demás fallos se propagan como excepciones HA, no como supuestos éxitos. Los scripts son responsables de solicitar confirmación humana antes de establecer `confirm: true`.

No hay proxy HTTP arbitrario, backup/restore por bridge, cambios de categorías/marcas/catálogo, recetas ni acceso a archivos/secretos. La única creación de catálogo es la compra rápida genérica definida por el backend. Las escrituras no tienen reintentos automáticos. El cliente evita también el retry interno de aiohttp 3.14.5 para PUT/DELETE usando una sesión privada con `_retry_connection=False`; no modifica la sesión HTTP compartida de HA. Si se pierde una respuesta o falla Telegram después de escribir, consulta `/compra` o `/menu` **antes de repetir un comando**: la escritura podría haberse completado.

## 6. Rotar, desactivar y hacer copias

- **Rotar**: Datos y ajustes → Regenerar clave → confirmar. Invalida la anterior inmediatamente. Bajo Supervisor se vuelve a anunciar y la entrada gestionada de la misma app actualiza su credencial automáticamente; comprueba su disponibilidad antes de ejecutar acciones. Solo una conexión manual avanzada exige actualizar la clave manualmente. No compartas la clave por Telegram ni la incluyas en capturas.
- **Desactivar bridge**: corta las siguientes llamadas de máquina y retira el anuncio; Ingress y la UI siguen disponibles. Se conserva la clave y la desactivación se respeta tras reiniciar/actualizar. Para volver, pulsa **Activar**; se reanuncia sin pedir campos de conexión.
- **Solo apagar Telegram**: vacía los chats permitidos y/o la entidad en **Configurar → Telegram** y guarda. No basta con desactivar la antigua automatización: en 1.2.0 la escucha es nativa. Las acciones HA de compra/menú siguen disponibles.
- La app guarda su clave en `/data/ha_bridge.json`, separada de la exportación JSON de datos. La exportación JSON no contiene esa clave ni sustituye la copia de seguridad HA.
- La copia de seguridad de la app debe incluir `/data`; la de HA incluye la configuración de la integración y su clave. **Trata ambas como secretos** y protege también las copias antiguas. Restaurar una copia antigua puede restaurar una clave anterior; rota después si procede.
- El origen interno descubierto es para la red de HA OS, no una URL pública. No expongas el bridge a Internet ni uses HTTP sin protección en una red no confiable. El cliente valida HTTPS normalmente y no sigue redirects que puedan filtrar Bearer.

## 7. Prueba manual en tu HA (pendiente de ejecutar allí)

1. Con app 1.1.0, integración 1.2.0 y Core reiniciado, comprueba que aparece la entrada sin escribir URL ni clave y que `get_shopping` devuelve la lista correcta sin Telegram. Si partes de 1.0.0, verifica ID de entrada, datos y opciones/chats conservados. Una conexión antes desactivada debe seguir desactivada hasta pulsar Activar.
2. Sin blueprint ni automatización activos para Menú y Compra, guarda entidad/chats en **Configurar → Telegram** y envía `/menuc`, `/compra` y `/menu semana`; comprueba el mismo bot/chat/tema de salida. Si actualizas desde 1.1.x con esas opciones ya autorizadas, comprueba que responde sin otra autorización. Vacía los campos y confirma que deja de responder; vuelve a configurarlos para seguir.
3. Envía `/comprar 2 Producto de prueba`. Comprueba en Ingress una sola línea con cantidad 2. Prueba marcar, desmarcar y +1/−1.
4. Si tienes el mismo nombre en dos marcas, busca ese nombre y comprueba que se pregunta cuál antes de escribir.
5. Añade dos platos en la misma comida. Edita uno, confirma y comprueba que el otro queda intacto. Quita uno y comprueba que pide confirmación.
6. Prueba Cancelar y después Limpiar comprados/Vaciar compra con datos de prueba; comprueba que catálogo y menú no cambian.
7. En un grupo, otro usuario no debe poder usar tus botones, pero sí abrir su propio panel si el grupo está permitido. Un chat no permitido no recibe respuesta ni produce compras.
8. Comprueba que los demás comandos de tu bot siguen funcionando. Prueba una recarga de la integración: un botón antiguo debe informar que caducó, sin repetir una compra.

## 8. Diagnóstico y alcance de las verificaciones

- **No aparece la integración:** revisa ruta de `manifest.json`, reinicia HA y comprueba los logs. No hace falta reinstalar Supervisor.
- **No aparece la entrada automática:** comprueba app 1.1.0 e integración 1.2.0, reinicio de Core y conexión activada. `pending`/`error` indican espera o fallo del anuncio; `unavailable` indica que no está disponible el canal Supervisor. Los reintentos no cambian claves ni bloquean la UI. `announced` no prueba que Core haya enlazado: revisa también Dispositivos y servicios y los registros sin publicar secretos.
- **Servidor no disponible:** arranca Core y la app; si falta el componente, instálalo mediante Marketplace o ZIP y reinicia Core. Espera al siguiente reintento o abre Añadir integración para consultar los descubrimientos. No publiques puertos ni regeneres claves como solución a un fallo de red. En modo manual avanzado, una URL Ingress o un redirect se rechazan deliberadamente.
- **Varias instalaciones o conflicto:** elige la app correcta y comprueba sus datos desde Ingress. Una instalación local y otra del repositorio no comparten `/data`; no se sustituye silenciosamente la entrada de una por otra.
- **Telegram no responde:** verifica chats en ambas integraciones, entidad event correcta, componente 1.2.0 cargado tras reiniciar Core y registros. No requiere automatización ni importar YAML. Prueba un comando de lectura nuevo, como `/menuc`. No añadas otro polling/webhook ni triggers legacy del bus.
- **Botón caducado:** es normal tras 10 minutos, uso previo, limpieza del caché o recarga. Abre `/menuc`/`/compra`/`/menu` de nuevo.
- **Timeout/error después de escribir:** no repitas a ciegas; consulta los datos. No hay reintento de escrituras ni reenvío de entrega Telegram.

Las verificaciones históricas de 1.0.0 incluyen módulos puros contra **servidor FastAPI/SQLite real**, cliente **aiohttp 3.14.5**, restauración JSON, rotación y autenticación. La salida Telegram usa una **fixture explícita que captura payloads**, no un bot real. Las fixtures TCP adversarias comprueban redirects y pérdida de respuesta. JSON/YAML, AST, plantillas Jinja con estados fixture y schemas con **probatio 0.13.0** y helpers `cv` fixture no equivalen a ejecutar Core. Ninguno de esos resultados históricos certifica el descubrimiento 1.1.0.

Interfaces contrastadas con fuentes oficiales del tag **2026.11.1**: [Telegram event.py](https://raw.githubusercontent.com/home-assistant/core/2026.11.1/homeassistant/components/telegram_bot/event.py), [bot.py](https://raw.githubusercontent.com/home-assistant/core/2026.11.1/homeassistant/components/telegram_bot/bot.py), [services.py](https://raw.githubusercontent.com/home-assistant/core/2026.11.1/homeassistant/components/telegram_bot/services.py), [services.yaml](https://raw.githubusercontent.com/home-assistant/core/2026.11.1/homeassistant/components/telegram_bot/services.yaml), [config_flow.py](https://raw.githubusercontent.com/home-assistant/core/2026.11.1/homeassistant/components/telegram_bot/config_flow.py), [config_entries.py](https://raw.githubusercontent.com/home-assistant/core/2026.11.1/homeassistant/config_entries.py) y [requirements.txt](https://raw.githubusercontent.com/home-assistant/core/2026.11.1/requirements.txt). Se usa **probatio**, no voluptuous; Core requiere Python ≥3.14.2. Los módulos puros siguen siendo importables en Python 3.11 para desarrollo.

Los resultados están en [VERIFICACION.md](https://github.com/JLInF97/menu-compra-ha/blob/main/VERIFICACION.md). [PRUEBAS.md](https://github.com/JLInF97/menu-compra-ha/blob/main/PRUEBAS.md) describe el procedimiento reproducible y los informes bajo `build/`. La [CI de 1.1.0](https://github.com/JLInF97/menu-compra-ha/actions/runs/45472915668) es histórica: no constituye una nueva ejecución de la integración 1.2.0. Sus pruebas y ZIP deben tener evidencias propias. Las fixtures Supervisor/Core y los esquemas aislados no son una instalación de Home Assistant real; esta guía no certifica CI nueva ni validación real de Core/Supervisor/Telegram.

**Confirmación manual histórica (1.0.0):** el usuario informó de funcionamiento en un Home Assistant de test, sin probar hardware aarch64. No se traslada esa confirmación al enlace automático 1.1.0. Sigue pendiente comprobarlo en Core/Supervisor real y con el bot real, además de hardware aarch64. Código bajo [licencia MIT](LICENSE).

## Anexo opcional histórico: blueprint 1.1.x

**No es un requisito ni un paso recomendado para Telegram nativo 1.2.0.** Se conserva el [YAML en su ruta Git estable](https://github.com/JLInF97/menu-compra-ha/blob/main/blueprints/automation/menu_compra/telegram.yaml), junto con `menu_compra.telegram_update`, para compatibilidad con el flujo 1.1.x. Marketplace no descarga `blueprints/`; el ZIP manual puede incluirlo sin que debas instalarlo.

Solo si necesitas mantener deliberadamente el flujo antiguo: abre **Ajustes → Automatizaciones y escenas → Blueprints → Importar blueprint**, pega la URL del YAML, previsualiza y revisa el código antes de importar. [Importar en HA](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FJLInF97%2Fmenu-compra-ha%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fmenu_compra%2Ftelegram.yaml). Selecciona la entrada Menú y Compra y la misma entidad event que sus opciones, con una sola automatización legacy. No dupliques una existente.

Para actualizar un blueprint importado utiliza **⋮ → Reimportar blueprint** tras revisar compatibilidad. Si se copió manualmente sin URL de origen, conserva su ruta `/config/blueprints/automation/menu_compra/telegram.yaml`, sustituye el YAML desde el repositorio/ZIP y recarga las automatizaciones; no va dentro de `custom_components/`. El blueprint proyecta campos simples del snapshot del trigger, sin objetos datetime ni anidados innecesarios. [Procedimiento oficial](https://www.home-assistant.io/docs/automation/using_blueprints/).

Tras actualizar el componente a 1.2.0, desactiva solo esa automatización antigua de Menú y Compra y usa la escucha nativa. No borres su archivo ni toques automatizaciones de otros usos. Compartir deduplicación reduce duplicados dentro de sus límites, pero no justifica mantener dos rutas activas como configuración normal.
