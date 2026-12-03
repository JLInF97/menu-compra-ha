# Canal BETA · participación voluntaria

**App 1.1.1b1 · Integración 1.2.1b1 · Rama `beta` · Canal de pruebas voluntario.**

Esta guía describe el canal opt-in. Consulta la release y sus resultados de CI para comprobar el estado de cada versión; esta guía no certifica un despliegue en tu HA. Si las versiones indicadas aún no aparecen, no continúes con otra versión por suposición. Las estables siguen siendo **app 1.1.0 e integración 1.2.0**, en `main`/release estable; no se sustituyen ni se modifican sus entregas históricas.

## Qué cambia y qué queda separado

El cambio del campo es **solo el nombre visible «Supermercado» → «Marca»**, también en Telegram. No hay migración de datos ni cambio de API: las claves `supermarket*` (por ejemplo, `supermarkets`, `supermarket_id`, `supermarket_name`), IDs y valores se conservan. Se mantienen SQLite 4, JSON 3 y bridge v1.

Para que ambas apps puedan convivir, esta integración beta añade **entradas separadas por instalación/origen**. El redescubrimiento solo actualiza la entrada de ese mismo origen; conserva el ID y las opciones de la entrada estable ya existente. Si aparecen varias apps, la selección exige elegir su identificador público. Una entrada nueva no hereda chats ni permisos Telegram de otra.

| Pieza | Cómo se elige la beta | Aislamiento |
| --- | --- | --- |
| **App 1.1.1b1** | Tienda de apps: `https://github.com/JLInF97/menu-compra-ha#beta` | Otra app, marcada **Beta**, con identidad, origen, `/data`, base de datos y clave bridge propios. No actualiza la app estable. |
| **Integración 1.2.1b1** | Marketplace/HACS: release prerelease **`v1.2.1b1`** del mismo repositorio, sin `#beta` | Actualiza el **único dominio `custom_components/menu_compra` de Core**. No es un segundo componente aislado: el código beta atiende tanto las entradas estables como las beta. |

Supervisor lee la **rama `beta`**, no el indicador prerelease de GitHub. La integración se obtiene de las **fuentes del tag `v1.2.1b1`** (`hacs.json`: `zip_release: false`), no del ZIP manual ni simplemente de la punta de la rama. La publicación beta debe usar **`prerelease: true` y `make_latest: false`**: `latest` estable y `main` deben permanecer intactos.

**No cambies Home Assistant Core al canal beta.** La integración requiere Core **2026.11.1 o posterior**; en estas versiones se utiliza Marketplace, sucesor integrado de HACS, sin instalar el antiguo HACS.

## Antes de probar

1. Crea una **copia de seguridad de Supervisor/Home Assistant** que incluya la app estable y la configuración de la integración. Protege esa copia: puede contener secretos.
2. **Exporta un JSON de la app estable** y guárdalo fuera de HA. Conserva el original y utiliza una **copia** para la prueba. El JSON contiene datos, no instalador, claves bridge ni opciones Telegram.
3. Anota qué entrada y app son las estables y sus opciones Telegram. No borres entradas, `.storage`, `/data`, claves ni automatizaciones para instalar la beta.
4. Por defecto, deja la **entrada Beta SIN chats permitidos**. Si vas a probar Telegram, prepara un chat de prueba distinto o pausa **solo Telegram de la entrada estable desde Configurar → Telegram**, guardando sus opciones antes de vaciarlas. Espera a que termine cualquier acción en curso.

## 1. Primero: integración beta y reinicio de Core

1. Si no está añadido, agrega `https://github.com/JLInF97/menu-compra-ha` en **Ajustes → Marketplace → Añadir desde enlace**, tipo **Integración**.
2. Abre **Ajustes → Dispositivos y servicios → Marketplace → dispositivo del repositorio Menú y Compra**. Su entidad **Pre-release** está deshabilitada por defecto: **habilita primero la entidad** en sus ajustes y **después enciende su interruptor**.
3. Vuelve a la ficha/actualización del repositorio, selecciona expresamente **1.2.1b1** (release **`v1.2.1b1`**) e instala. En un entorno antiguo que ya use HACS, utiliza su opción equivalente para mostrar prereleases; no lo instales en el Core actual.
4. **Reinicia Home Assistant Core**, no solo la app. Comprueba que se ha cargado **1.2.1b1** y que la entrada estable conserva sus opciones y permite una lectura. Esta actualización del componente afecta también a la app estable, aunque sus datos y versión no cambien.

## 2. Después: instalar la nueva app Beta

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

## Volver a estable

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
