# Canal BETA · integración 1.3.0b1 con app normal 1.1.1

**Beta actual solo de integración: 1.3.0b1. La app normal permanece en 1.1.1, sin actualizarla ni instalar otra.** No añadas el repositorio `#beta`, no uses la app Beta antigua y no cambies Core al canal beta. La referencia estable sigue siendo integración **1.2.1** en `main`; ni esa rama ni la app ni `repository.yaml` cambian por esta beta. Consulta la disponibilidad de `v1.3.0b1` en [Releases](https://github.com/JLInF97/menu-compra-ha/releases); esta guía no certifica publicación, CI nueva ni instalación real.

## Probar 1.3.0b1 sin cambiar de app

1. Crea copia de Supervisor/HA y exporta JSON. Anota entrada y opciones Telegram. No borres entradas, `.storage`, `/data` ni claves.
2. Con app normal **1.1.1** en marcha y **Core 2026.11.1 o posterior**, añade `https://github.com/JLInF97/menu-compra-ha` en **Marketplace → Añadir desde enlace**, tipo **Integración**, sin fragmento de rama. En HACS ya instalado usa su opción equivalente para mostrar prereleases; no instales el HACS antiguo en Core actual.
3. En **Dispositivos y servicios → Marketplace → dispositivo del repositorio Menú y Compra**, **habilita primero la entidad Pre-release** (deshabilitada por defecto) y **después enciende el interruptor**. Selecciona expresamente **1.3.0b1** / `v1.3.0b1` e instala solo la integración.
4. **Reinicia Home Assistant Core**, no solo la app. Comprueba versión cargada, ID de entrada, lecturas y opciones Telegram conservadas. Un único dominio `custom_components/menu_compra` atiende todas las entradas: no es un segundo componente aislado.
5. Usa tu entidad de eventos Telegram y chats existentes en **Configurar → Telegram**; dejar los campos vacíos desactiva la escucha. No crees otro bot/receptor ni automatización. No asignes la misma entidad y chats a dos entradas activas.

La app conserva todos sus archivos, versión, identidad, datos, origen, clave y entrada. No hay migración; SQLite 4, JSON 3, bridge v1 y claves `supermarket*` no cambian. Las compras de prueba se hacen sobre **la misma base**: exporta antes y usa datos de prueba conscientemente.

## Compra compacta y lotes

- `/compra`: cantidades compactas (**1ud** → nombre sin prefijo; **2ud** → `2x nombre`; **1.4kg** → `1,4kg x nombre`), con marcar/desmarcar y quitar. Sin IDs públicos, contadores, botones ±1 ni paginación manual de compra. Quitar, Limpiar comprados y Vaciar conservan su segunda confirmación.
- Las listas grandes se dividen automáticamente en varios mensajes sin omitir filas: límite de texto de Telegram **4096 caracteres**, con margen conservador UTF-16, y presupuesto de implementación **100 botones por mensaje** (no se presenta como un límite oficial de Telegram). El orden de filas y botones corresponde al snapshot mostrado: el tercer Marcar actúa sobre el tercer producto de ese panel, sin mostrar números ni resolver de nuevo posiciones al pulsar.
- `/comprar leche, 2 pan, 1,4 manzanas`: tres solicitudes; la coma entre dígitos es decimal y la coma separadora delimita productos. También se admite punto: `/comprar 1.4 manzanas, huevos`. Cada cantidad se aplica solo al producto que la sigue; sin cantidad se usa 1.
- Se valida la sintaxis completa antes de escribir (máximo **20 productos**, sin segmentos vacíos). Después cada producto se procesa por separado, con **errores parciales** y elección explícita si hay varias marcas. Si falla el backend, se detiene el resto y se informa de añadidos confirmados, producto interrumpido y no intentados; un éxito no se revierte: **el lote no es atómico**. Una respuesta perdida puede ocultar una escritura completada; consulta `/compra` antes de repetir. No se elige el primer candidato ni se reintentan escrituras automáticamente.
- Caducidad de botones **10 minutos**, un solo uso, actor/chat/bot/tema, deduplicación y confirmaciones permanecen. Los callbacks usan nonces opacos y el snapshot de identidad, no IDs públicos ni índices de la lista actual. Ver [seguridad y comandos](HA_TELEGRAM.md).

## Volver a estable y publicar tú mismo

Apaga Pre-release, **selecciona e instala explícitamente la última integración estable** (referencia **1.2.1**) y reinicia Core. **Apagar Pre-release NO realiza un downgrade automático.** La app continúa en 1.1.1 y conserva las compras; no hay rollback automático de datos ni una segunda base a fusionar.

La [CLI pública y su guía PUBLICAR.md](PUBLICAR.md) permiten al propietario preparar y publicar la promoción estable después de probar la beta ya publicada. La publicación beta debe usar `prerelease: true` y `make_latest: false`, sin tocar `main`/latest estable. Assets de esta entrega: ZIP de integración, fuentes y SHA256, **sin nuevo instalador de app**; construir los tres ZIP en CI es una regresión, no una actualización requerida de la app.

## Archivo: antigua app Beta 1.1.1b1 / integración 1.2.1b1

El [procedimiento original archivado en v1.2.1b1](https://github.com/JLInF97/menu-compra-ha/blob/v1.2.1b1/BETA.md) describe otra app con otra identidad/base. **No lo sigas para instalar 1.3.0b1.** Si ya tienes esa app antigua, consulta el [paso seguro a estable](INSTALACION.md#pasar-de-la-app-beta-a-estable); no hay fusión de datos.

<details>
<summary>Procedimiento histórico conservado (no aplicable a la beta actual)</summary>

Esta sección conserva el procedimiento **histórico** de la beta app **1.1.1b1** / integración **1.2.1b1**. No es el quickstart actual ni exige instalar el componente beta para usar la estable. La integración **1.2.1 estable sigue admitiendo app Beta 1.1.1b1**, pero esa beta queda como versión antigua: su rama y prerelease no se actualizan con esta promoción.

Consulta la disponibilidad, notas y CI de cada versión concreta: [beta v1.2.1b1](https://github.com/JLInF97/menu-compra-ha/releases/tag/v1.2.1b1), [fuentes de la beta](https://github.com/JLInF97/menu-compra-ha/tree/v1.2.1b1) y [Releases](https://github.com/JLInF97/menu-compra-ha/releases). Las entregas previas [app 1.1.0](https://github.com/JLInF97/menu-compra-ha/releases/tag/v1.1.0) e [integración 1.2.0](https://github.com/JLInF97/menu-compra-ha/releases/tag/v1.2.0) conservan su historia. Esta guía no certifica una nueva publicación, CI ni despliegue en tu HA.

**Salir de la app Beta no convierte su identidad ni fusiona datos.** Exporta Beta si quieres guardar cambios, pausa Telegram de ambas entradas y las acciones en curso, instala/actualiza integración estable 1.2.1 y reinicia Core; después actualiza/instala la app normal 1.1.1. Si trasladas datos, usa una **COPIA del JSON del origen elegido: reemplaza el destino, no mezcla**. Si ambas bases cambiaron hay que decidir qué datos conservar. Verifica antes de reactivar Telegram; detén Beta, deshabilita su autoarranque y solo su entrada para evitar dos escritores. El [procedimiento completo](INSTALACION.md#pasar-de-la-app-beta-a-estable) prevalece sobre la vuelta histórica a 1.2.0 de abajo. No hay sincronización ni rollback automático de datos.

---

## Procedimiento histórico de la beta (no necesario para instalar la estable)

## Qué cambia y qué queda separado

El cambio del campo es **solo el nombre visible «Supermercado» → «Marca»**, también en Telegram. No hay migración de datos ni cambio de API: las claves `supermarket*` (por ejemplo, `supermarkets`, `supermarket_id`, `supermarket_name`), IDs y valores se conservan. Se mantienen SQLite 4, JSON 3 y bridge v1.

Para que ambas apps puedan convivir, esta integración beta añade **entradas separadas por instalación/origen**. El redescubrimiento solo actualiza la entrada de ese mismo origen; conserva el ID y las opciones de la entrada estable ya existente. Si aparecen varias apps, la selección exige elegir su identificador público. Una entrada nueva no hereda chats ni permisos Telegram de otra.

| Pieza | Cómo se elige la beta | Aislamiento |
| --- | --- | --- |
| **App 1.1.1b1** | Tienda de apps: `https://github.com/JLInF97/menu-compra-ha#beta` | Otra app, marcada **Beta**, con identidad, origen, `/data`, base de datos y clave bridge propios. No actualiza la app estable. |
| **Integración 1.2.1b1** | Marketplace/HACS: release prerelease **`v1.2.1b1`** del mismo repositorio, sin `#beta` | Actualiza el **único dominio `custom_components/menu_compra` de Core**. No es un segundo componente aislado: el código beta atiende tanto las entradas estables como las beta. |

Supervisor lee la **rama `beta`**, no el indicador prerelease de GitHub. La integración se obtiene de las **fuentes del tag `v1.2.1b1`** (`hacs.json`: `zip_release: false`), no del ZIP manual ni simplemente de la punta de la rama. En aquella entrega, la publicación beta debía usar **`prerelease: true` y `make_latest: false`**: `latest` estable y `main` debían permanecer intactos durante la publicación beta. Esta restricción histórica no describe la promoción estable posterior.

**No cambies Home Assistant Core al canal beta.** La integración requiere Core **2026.11.1 o posterior**; en estas versiones se utiliza Marketplace, sucesor integrado de HACS, sin instalar el antiguo HACS.

## Antes de probar

1. Crea una **copia de seguridad de Supervisor/Home Assistant** que incluya la app estable y la configuración de la integración. Protege esa copia: puede contener secretos.
2. **Exporta un JSON de la app estable** y guárdalo fuera de HA. Conserva el original y utiliza una **copia** para la prueba. El JSON contiene datos, no instalador, claves bridge ni opciones Telegram.
3. Anota qué entrada y app son las estables y sus opciones Telegram. No borres entradas, `.storage`, `/data`, claves ni automatizaciones para instalar la beta.
4. Por defecto, deja la **entrada Beta SIN chats permitidos**. Si vas a probar Telegram, prepara un chat de prueba distinto o pausa **solo Telegram de la entrada estable desde Configurar → Telegram**, guardando sus opciones antes de vaciarlas. Espera a que termine cualquier acción en curso.

## 1. Primero: integración beta y reinicio de Core (histórico)

1. Si no está añadido, agrega `https://github.com/JLInF97/menu-compra-ha` en **Ajustes → Marketplace → Añadir desde enlace**, tipo **Integración**.
2. Abre **Ajustes → Dispositivos y servicios → Marketplace → dispositivo del repositorio Menú y Compra**. Su entidad **Pre-release** está deshabilitada por defecto: **habilita primero la entidad** en sus ajustes y **después enciende su interruptor**.
3. Vuelve a la ficha/actualización del repositorio, selecciona expresamente **1.2.1b1** (release **`v1.2.1b1`**) e instala. En un entorno antiguo que ya use HACS, utiliza su opción equivalente para mostrar prereleases; no lo instales en el Core actual.
4. **Reinicia Home Assistant Core**, no solo la app. Comprueba que se ha cargado **1.2.1b1** y que la entrada estable conserva sus opciones y permite una lectura. Esta actualización del componente afecta también a la app estable, aunque sus datos y versión no cambien.

## 2. Después: instalar la nueva app Beta (histórico)

1. En **Ajustes → Aplicaciones → Instalar aplicación → ⋮ → Repositorios**, añade exactamente:

   ```text
   https://github.com/JLInF97/menu-compra-ha#beta
   ```

2. Busca el repositorio y la app marcados **Beta**, comprueba **1.1.1b1** e **instala como app nueva**, sin actualizar ni desinstalar la estable. Inicia, revisa Registro y abre su Interfaz web por Ingress. Identifica bien ambas barras laterales.
3. La Beta arranca con su propio almacenamiento. Restaura **solo en la Beta una COPIA del JSON exportado de la estable**: reemplaza el destino, no mezcla los datos ni cambia la estable. Evita escrituras concurrentes durante la restauración.
4. Comprueba menú, compra, catálogo, precios y cantidades en la Beta. La app tiene **bridge y entrada propios**; comprueba el descubrimiento y elige explícitamente la instalación Beta si se solicita. En HA OS el enlace normal **no requiere URL ni copiar una clave**. No reutilices el origen ni la clave de la estable.
5. Confirma la entrada de destino con una lectura `menu_compra.get_shopping`, usando **su `config_entry_id`**. `announced` solo acredita que Supervisor aceptó el anuncio, no que Core haya cargado la entrada. Mantén **chats vacíos** en Beta hasta verificar el destino.

Cada app mantiene una única base para sus usuarios, pero **estable y Beta no comparten base de datos ni sincronizan cambios**. Las pruebas sobre la copia Beta no actualizan los datos de la estable.

## Telegram: evitar dos escritores

- **No asignes la misma entidad de bot y los mismos chats a las entradas estable y Beta simultáneamente.** Un mismo comando podría modificar ambas bases; no confíes en la deduplicación para aislar entradas.
- La opción más segura es probar primero **sin Telegram**. Para activarlo, usa otro chat de prueba permitido también por Telegram Bot, o pausa únicamente Telegram de la entrada estable desde sus opciones antes de reutilizar ese chat en Beta.
- No crees otro receptor/polling/webhook. No borres ni desactives automatizaciones de otros usos del bot. Si mantienes una automatización legacy de Menú y Compra, evita también que sea un segundo escritor.
- Selecciona la entrada Beta y su entidad/chats conscientemente. Tras configurar, abre un panel nuevo y comprueba que una única escritura de prueba aparece **solo en la Beta**.

## Volver a la estable anterior 1.2.0 (procedimiento histórico)

1. Si quieres conservar los cambios de prueba, **exporta JSON de la Beta** antes de detenerla. Guarda también la copia original estable: no hay fusión ni retorno automático de los cambios.
2. Desactiva Telegram de Beta desde sus opciones, espera a que terminen las acciones en curso y **detén la app Beta antes de reactivar los chats de la estable**. Deshabilita su inicio automático si no vas a seguir probándola. En **Dispositivos y servicios**, deshabilita **solo la entrada Beta** antes de bajar de versión del componente: así no intentará conectar contra una app detenida. No borres la entrada estable ni los datos de ninguna app.
3. Apaga **Pre-release** en Marketplace y **selecciona e instala explícitamente la última integración estable** (base estable de esta guía: **1.2.0**). **Apagar Pre-release NO realiza un downgrade automático.** Utiliza la selección de versión/reinstalación del gestor y comprueba la versión antes de confirmar.
4. **Reinicia Core** y verifica la versión estable cargada, la entrada estable y una lectura contra su app **1.1.0**. Después reactiva su Telegram si lo pausaste, comprobando que Beta está detenida y sin chats activos.
5. Continúa con los datos propios de la app estable: **no contienen los cambios de las pruebas Beta**. Importar un JSON Beta sería una restauración explícita que reemplaza datos, no una sincronización; conserva copias y valida compatibilidad antes de hacerlo. No se promete rollback automático de datos.

## Estado y referencias

Las evidencias históricas no acreditan esta beta. Consulta las notas y los resultados de CI del commit/release concretos antes de instalar; las pruebas locales, los contenedores y las fixtures no sustituyen una instalación en tu Core/Supervisor con Telegram real ni en hardware aarch64 físico.

- [Instalación estable](INSTALACION.md#instalación-nueva) · [Telegram y acciones](HA_TELEGRAM.md) · [Enlace automático](ENLACE_AUTOMATICO.md).
- [Releases](https://github.com/JLInF97/menu-compra-ha/releases) · [Actions](https://github.com/JLInF97/menu-compra-ha/actions).
- Referencias oficiales: [Marketplace y Pre-release](https://www.home-assistant.io/integrations/marketplace/), [repositorios y rama/identidad](https://contributors.home-assistant.io/apps/guides/repository/) y [canal beta de apps](https://contributors.home-assistant.io/apps/guides/presentation/#offer-a-beta-channel).

</details>
