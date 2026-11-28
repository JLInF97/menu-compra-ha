# Menú y Compra · Home Assistant y Telegram

**Integración 1.1.1 · App 1.1.0 · Home Assistant Core 2026.11.1 o posterior.**

Telegram es **opcional**. Esta integración reutiliza tu **Telegram Bot de Home Assistant existente**: no crea otro bot, no añade un segundo receptor/polling y no necesita que copies su token. La app y su única base de datos siguen funcionando por Ingress aunque desactives esta conexión.

## 1. Instalar o actualizar las dos piezas

La [guía de instalación](https://github.com/JLInF97/menu-compra-ha/blob/main/INSTALACION.md) centraliza los pasos completos:

- **Nueva instalación:** app **1.1.0** desde la **tienda de aplicaciones** → integración **1.1.1** desde **Ajustes → Marketplace**, repositorio personalizado `https://github.com/JLInF97/menu-compra-ha`, tipo **Integración** → **reinicio de Core**.
- **App 1.1.0 ya instalada:** solo actualiza la integración a **1.1.1** y reinicia Core; no necesitas actualizar la app.
- **Desde 1.0.0:** copia de seguridad → integración **1.1.1** → reinicio de Core → actualización de **la misma app** a **1.1.0**. Mantén datos, clave, entrada y automatización.
- **Componente copiado manualmente:** puedes adoptarlo con Marketplace en el mismo dominio `menu_compra`, sin borrar primero la carpeta, la entrada, `.storage`, la base ni las automatizaciones. [Adopción paso a paso](https://github.com/JLInF97/menu-compra-ha/blob/main/INSTALACION.md#adoptar-una-integración-copiada-manualmente).
- **Alternativa ZIP:** app `menu-compra-ha-1.1.0-instalar.zip`; integración `menu-compra-ha-1.1.1-integracion.zip`. Consulta disponibilidad en [Releases](https://github.com/JLInF97/menu-compra-ha/releases).

Core 2026.11 incorpora Marketplace, sucesor de HACS: no instales el HACS antiguo. El repositorio se añade por URL; no se afirma presencia ni aprobación en el catálogo global. **Marketplace instala solo `custom_components/menu_compra`: no descarga la app ni el blueprint.** La app tampoco instala el componente por sí sola. Para Telegram debes importar el blueprint por separado, como se indica más abajo.

No cambies de app local a app del repositorio como si fuera una actualización: tienen identificadores y **dos `/data` separados**. [Migración explícita de datos](https://github.com/JLInF97/menu-compra-ha/blob/main/INSTALACION.md#migrar-de-app-local-a-app-del-repositorio).

El enlace normal bajo Supervisor es automático, **sin URL ni clave que rellenar**. Una app nueva activa la conexión al arrancar; una actualización conserva la clave y su estado, incluido `enabled: false`. Si quieres habilitarla, pulsa **Activar** en Datos y ajustes. Para la misma instalación se conservan ID de entrada, entidad Telegram, chats y opciones; otra instalación requiere resolver la selección/conflicto, nunca se sustituye en silencio.

No publiques el puerto 8099, no actives `host_network` ni permisos ampliados `hassio_api`/`homeassistant_api`, y no uses la URL de Ingress como origen. Supervisor entrega la identidad y el descubrimiento por su canal autenticado; la clave bridge no es el token Telegram ni una clave de HA. [Detalles del enlace automático](https://github.com/JLInF97/menu-compra-ha/blob/main/ENLACE_AUTOMATICO.md).

`/menu` muestra por defecto la semana actual completa de lunes a domingo. Cada día tiene encabezado, fecha **DD/MM/YY**, guiones y Comida/Cena, también con huecos vacíos. Semana anterior / Semana siguiente / Semana actual navegan por semanas; si se supera el límite de Telegram se divide la lectura en varios mensajes sin omitir platos. **Gestionar platos** abre aparte la edición y el borrado, sin ensuciar la vista semanal.

## 2. Comprobar la entrada automática y configurar Telegram

Después del reinicio, con la app activa, ve a **Ajustes → Dispositivos y servicios** y comprueba la entrada **Menú y Compra**. Con una sola app descubierta, la entrada se crea automáticamente sin campos de URL/contraseña; si abres **Añadir integración → Menú y Compra**, también se consultan los descubrimientos. Con varias apps debes elegir la instalación; no se selecciona una arbitrariamente ni se cambia una entrada a otra app sin decisión explícita.

Abre **Configurar/Opciones** de la entrada para autorizar Telegram explícitamente:

- **Entidad de eventos Telegram**: opcional. Selecciona `event.…` de tu integración Telegram Bot existente, no una entidad notify.
- **Chats permitidos**: IDs numéricos separados por comas. **Vacío desactiva Telegram**, aunque hayas seleccionado una entidad. Por ejemplo, `123456789, -1001234567890` son IDs de ejemplo, no valores que debas copiar.

Solo se admite **una entrada** Menú y Compra; las acciones exigen además `config_entry_id` explícito. El descubrimiento no autoriza grupos ni chats y conserva las opciones Telegram existentes. Para apagar Telegram, vacía los chats (y, opcionalmente, elimina la entidad). No hay sensores ni sondeo periódico de los datos: las consultas leen el backend al pedirlas. La actualización automática de host/credenciales de la misma app conserva el ID; **Reconfigurar/reauth** de una entrada gestionada obtiene la clave de Supervisor sin pedirte que la escribas.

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

## 3. Crear la automatización del blueprint

**HACS/Marketplace no descarga el blueprint.** En **Ajustes → Automatizaciones y escenas → Blueprints → Importar blueprint**, pega esta URL del proyecto:

```text
https://github.com/JLInF97/menu-compra-ha/blob/main/blueprints/automation/menu_compra/telegram.yaml
```

[Importar blueprint en Home Assistant](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FJLInF97%2Fmenu-compra-ha%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fmenu_compra%2Ftelegram.yaml)

1. Pulsa **Previsualizar**, revisa el contenido y confirma **Importar blueprint**. El enlace anterior abre ese diálogo con la URL rellenada.
2. Abre **Menú y Compra · Telegram (Core 2026.11.1)** y crea una automatización.
3. Elige la **entrada de Menú y Compra** y la **misma entidad event de Telegram** configurada en sus opciones.
4. Guarda y activa **una sola automatización** de este blueprint por entrada.

Si ya tienes una automatización, consérvala. Para actualizar un blueprint importado usa **⋮ → Reimportar blueprint** tras revisar compatibilidad. Si lo copiaste manualmente sin URL de origen, actualiza el YAML en su ruta actual desde el ZIP de integración o el repositorio y recarga las automatizaciones. No importes otra copia ni crees una segunda automatización para sustituirlo a ciegas. La alternativa manual es `/config/blueprints/automation/menu_compra/telegram.yaml`; no va dentro de `custom_components/`. [Procedimiento oficial de importación](https://www.home-assistant.io/docs/automation/using_blueprints/).

Usa cambios de estado de `event.…`, cuyo estado es un timestamp. No usa los antiguos triggers de bus `telegram_command` o `telegram_callback`. Exige estado anterior existente/válido, timestamp nuevo y `event_type` command/callback. Descarta restauraciones, eventos de texto, envíos del bot y cambios de atributos sin timestamp nuevo. El primer evento después de que la entidad esté `unknown`/`unavailable` puede servir solo para inicializar el timestamp: vuelve a escribir `/menuc` si el primero no obtiene respuesta.

El blueprint envía un snapshot de los campos simples del trigger, no los atributos de un evento posterior que haya llegado durante la acción. Excluye fechas `datetime` y objetos anidados innecesarios para que el resultado nativo de la plantilla siga siendo un diccionario válido. El servicio valida entidad, timestamp reciente, registro de entidades Telegram, bot y chat de nuevo. El destino de respuesta se deriva de `entity_registry.config_entry_id`; nunca se selecciona el primer bot ni el primer chat por defecto. La acción interna `telegram_update` está destinada a esta automatización; **no la conectes directamente a un webhook público**. Los usuarios con permiso para ejecutar acciones HA ya pueden ejecutar las acciones de compra/menú: no es una frontera de permisos entre administradores HA.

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

**Ambigüedad:** si hay productos coincidentes en varios supermercados, no se añade nada y aparecen botones de selección por ID y supermercado. Hay páginas si hay más opciones. Nunca se elige una tienda arbitraria. El catálogo se administra en la app, no desde Telegram.

**Confirmaciones:** Quitar, Limpiar comprados y Vaciar compra siempre requieren pulsar un segundo botón de confirmación. Vaciar/limpiar solo elimina líneas de compra; conserva catálogo, historial y menú. Los botones de marcado fijan `checked=true/false`, no alternan a ciegas. −1 no elimina una línea al llegar al mínimo: el backend devuelve un error.

**Botones temporales:** prefijo `mc:` y nonce opaco de 19 bytes, sin IDs ni instrucciones manipulables en el callback. Caducan en **10 minutos** y son de **un solo uso**, incluso navegación; abre el panel de nuevo para refrescarlo. La integración conserva como máximo 4096 botones y 4096 IDs de updates (deduplicación de 1 hora). Los protege con un lock, consume el nonce antes de escribir y rechaza otro actor/chat/bot/tema. Se comprueba la identidad actual de filas/productos/platos antes de mutar; los botones antiguos de un JSON restaurado con IDs reutilizados no deben actuar sobre un contenido distinto. Una confirmación de vaciado se invalida si cambia el conjunto, estado o cantidad de sus líneas.

La deduplicación y sesiones son **volátiles**, no una segunda base de datos: se pierden al recargar/reiniciar HA. No garantizan exactamente-una-vez entre reinicios, tras agotar el caché o fuera del TTL. El backend no ofrece revisión condicional/transacción entre lectura de identidad y escritura: para restaurar JSON, desactiva temporalmente la automatización y no hagas acciones concurrentes. Un registro restaurado idéntico no puede distinguirse de su versión anterior solo por sus campos.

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

No hay proxy HTTP arbitrario, backup/restore por bridge, cambios de categorías/supermercados/catálogo, recetas ni acceso a archivos/secretos. La única creación de catálogo es la compra rápida genérica definida por el backend. Las escrituras no tienen reintentos automáticos. El cliente evita también el retry interno de aiohttp 3.14.5 para PUT/DELETE usando una sesión privada con `_retry_connection=False`; no modifica la sesión HTTP compartida de HA. Si se pierde una respuesta o falla Telegram después de escribir, consulta `/compra` o `/menu` **antes de repetir un comando**: la escritura podría haberse completado.

## 6. Rotar, desactivar y hacer copias

- **Rotar**: Datos y ajustes → Regenerar clave → confirmar. Invalida la anterior inmediatamente. Bajo Supervisor se vuelve a anunciar y la entrada gestionada de la misma app actualiza su credencial automáticamente; comprueba su disponibilidad antes de ejecutar acciones. Solo una conexión manual avanzada exige actualizar la clave manualmente. No compartas la clave por Telegram ni la incluyas en capturas.
- **Desactivar bridge**: corta las siguientes llamadas de máquina y retira el anuncio; Ingress y la UI siguen disponibles. Se conserva la clave y la desactivación se respeta tras reiniciar/actualizar. Para volver, pulsa **Activar**; se reanuncia sin pedir campos de conexión.
- **Solo apagar Telegram**: vacía chats permitidos y/o desactiva su automatización. Las acciones HA de compra/menú siguen disponibles.
- La app guarda su clave en `/data/ha_bridge.json`, separada de la exportación JSON de datos. La exportación JSON no contiene esa clave ni sustituye la copia de seguridad HA.
- La copia de seguridad de la app debe incluir `/data`; la de HA incluye la configuración de la integración y su clave. **Trata ambas como secretos** y protege también las copias antiguas. Restaurar una copia antigua puede restaurar una clave anterior; rota después si procede.
- El origen interno descubierto es para la red de HA OS, no una URL pública. No expongas el bridge a Internet ni uses HTTP sin protección en una red no confiable. El cliente valida HTTPS normalmente y no sigue redirects que puedan filtrar Bearer.

## 7. Prueba manual en tu HA (pendiente de ejecutar allí)

1. Con app 1.1.0, integración 1.1.1 y Core reiniciado, comprueba que aparece la entrada sin escribir URL ni clave y que `get_shopping` devuelve la lista correcta sin Telegram. Si partes de 1.0.0, verifica ID de entrada, datos y opciones/chats conservados. Una conexión antes desactivada debe seguir desactivada hasta pulsar Activar.
2. En un chat permitido envía `/menuc`, `/compra` y `/menu semana`; comprueba el mismo bot/chat/tema de salida.
3. Envía `/comprar 2 Producto de prueba`. Comprueba en Ingress una sola línea con cantidad 2. Prueba marcar, desmarcar y +1/−1.
4. Si tienes el mismo nombre en dos supermercados, busca ese nombre y comprueba que se pregunta cuál antes de escribir.
5. Añade dos platos en la misma comida. Edita uno, confirma y comprueba que el otro queda intacto. Quita uno y comprueba que pide confirmación.
6. Prueba Cancelar y después Limpiar comprados/Vaciar compra con datos de prueba; comprueba que catálogo y menú no cambian.
7. En un grupo, otro usuario no debe poder usar tus botones, pero sí abrir su propio panel si el grupo está permitido. Un chat no permitido no recibe respuesta ni produce compras.
8. Comprueba que los demás comandos de tu bot siguen funcionando. Prueba una recarga de la integración: un botón antiguo debe informar que caducó, sin repetir una compra.

## 8. Diagnóstico y alcance de las verificaciones

- **No aparece la integración:** revisa ruta de `manifest.json`, reinicia HA y comprueba los logs. No hace falta reinstalar Supervisor.
- **No aparece la entrada automática:** comprueba app 1.1.0 e integración 1.1.1, reinicio de Core y conexión activada. `pending`/`error` indican espera o fallo del anuncio; `unavailable` indica que no está disponible el canal Supervisor. Los reintentos no cambian claves ni bloquean la UI. `announced` no prueba que Core haya enlazado: revisa también Dispositivos y servicios y los registros sin publicar secretos.
- **Servidor no disponible:** arranca Core y la app; si falta el componente, instálalo mediante Marketplace o ZIP y reinicia Core. Espera al siguiente reintento o abre Añadir integración para consultar los descubrimientos. No publiques puertos ni regeneres claves como solución a un fallo de red. En modo manual avanzado, una URL Ingress o un redirect se rechazan deliberadamente.
- **Varias instalaciones o conflicto:** elige la app correcta y comprueba sus datos desde Ingress. Una instalación local y otra del repositorio no comparten `/data`; no se sustituye silenciosamente la entrada de una por otra.
- **Telegram no responde:** verifica chats en ambas integraciones, entidad event correcta, automatización activada y traza. Tras `unknown`, repite un comando. No sustituyas el blueprint por eventos legacy del bus.
- **Botón caducado:** es normal tras 10 minutos, uso previo, limpieza del caché o recarga. Abre `/menuc`/`/compra`/`/menu` de nuevo.
- **Timeout/error después de escribir:** no repitas a ciegas; consulta los datos. No hay reintento de escrituras ni reenvío de entrega Telegram.

Las verificaciones históricas de 1.0.0 incluyen módulos puros contra **servidor FastAPI/SQLite real**, cliente **aiohttp 3.14.5**, restauración JSON, rotación y autenticación. La salida Telegram usa una **fixture explícita que captura payloads**, no un bot real. Las fixtures TCP adversarias comprueban redirects y pérdida de respuesta. JSON/YAML, AST, plantillas Jinja con estados fixture y schemas con **probatio 0.13.0** y helpers `cv` fixture no equivalen a ejecutar Core. Ninguno de esos resultados históricos certifica el descubrimiento 1.1.0.

Interfaces contrastadas con fuentes oficiales del tag **2026.11.1**: [Telegram event.py](https://raw.githubusercontent.com/home-assistant/core/2026.11.1/homeassistant/components/telegram_bot/event.py), [bot.py](https://raw.githubusercontent.com/home-assistant/core/2026.11.1/homeassistant/components/telegram_bot/bot.py), [services.py](https://raw.githubusercontent.com/home-assistant/core/2026.11.1/homeassistant/components/telegram_bot/services.py), [services.yaml](https://raw.githubusercontent.com/home-assistant/core/2026.11.1/homeassistant/components/telegram_bot/services.yaml), [config_flow.py](https://raw.githubusercontent.com/home-assistant/core/2026.11.1/homeassistant/components/telegram_bot/config_flow.py), [config_entries.py](https://raw.githubusercontent.com/home-assistant/core/2026.11.1/homeassistant/config_entries.py) y [requirements.txt](https://raw.githubusercontent.com/home-assistant/core/2026.11.1/requirements.txt). Se usa **probatio**, no voluptuous; Core requiere Python ≥3.14.2. Los módulos puros siguen siendo importables en Python 3.11 para desarrollo.

Los resultados están en [VERIFICACION.md](https://github.com/JLInF97/menu-compra-ha/blob/main/VERIFICACION.md). [PRUEBAS.md](https://github.com/JLInF97/menu-compra-ha/blob/main/PRUEBAS.md) describe el procedimiento reproducible y los informes bajo `build/`. La [CI de 1.1.0](https://github.com/JLInF97/menu-compra-ha/actions/runs/45472915668) es histórica: no constituye una nueva ejecución de la integración 1.1.1. Sus pruebas y ZIP deben tener evidencias propias. Las fixtures Supervisor/Core y los esquemas aislados no son una instalación de Home Assistant real; esta guía no certifica CI nueva ni validación real de Core/Supervisor/Telegram.

**Confirmación manual histórica (1.0.0):** el usuario informó de funcionamiento en un Home Assistant de test, sin probar hardware aarch64. No se traslada esa confirmación al enlace automático 1.1.0. Sigue pendiente comprobarlo en Core/Supervisor real y con el bot real, además de hardware aarch64. Código bajo [licencia MIT](LICENSE).
