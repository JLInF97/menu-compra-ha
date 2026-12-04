# Menú y Compra para Home Assistant

**Beta de integración 1.3.0b1 · app normal estable 1.1.1, sin actualizarla.** Esta entrega cambia solo Telegram: compra compacta y varios productos separados por comas. No instala ni requiere una app Beta, ni añadir `#beta`. La integración estable de referencia sigue siendo **1.2.1**; la beta no cambia `main`, la app ni `repository.yaml`. «Marca» sigue siendo solo presentación: se conservan claves `supermarket*`, IDs y valores, sin migración.

<img src="menu_compra/icon.png" alt="Icono de Menú y Compra" width="96" height="96">

Menú semanal, lista de la compra compartida y catálogo con precios por marca, en castellano. Los datos se guardan en tu Home Assistant OS, en una única base SQLite; sin cuentas propias de la app ni servicios de IA.

## Probar la beta solo de integración

Necesitas **Core 2026.11.1 o posterior** y tu app normal **1.1.1** funcionando. No cambies Core al canal beta ni cambies de app.

1. Haz copia de seguridad de Supervisor/HA y exporta un JSON de la app. Conserva ID de entrada y opciones Telegram; no borres datos, claves ni entradas.
2. Añade `https://github.com/JLInF97/menu-compra-ha` a **Ajustes → Marketplace → Añadir desde enlace**, tipo **Integración**. En HACS ya instalado utiliza su opción equivalente para mostrar prereleases.
3. En **Dispositivos y servicios → Marketplace → dispositivo del repositorio Menú y Compra**, **habilita primero la entidad Pre-release**, deshabilitada por defecto, y **después enciende su interruptor**. Selecciona expresamente **1.3.0b1** / `v1.3.0b1` si está disponible en la release.
4. Instala solo la integración y **reinicia Home Assistant Core**, no solo la app. Esta conserva **1.1.1**, identidad, `/data`, base, clave y entrada. No hace falta actualizarla ni usar `#beta`.
5. Comprueba `/compra` y `/comprar leche, 2 pan, 1,4 manzanas` en tu Telegram existente. Para configurarlo por primera vez: **Menú y Compra → Configurar → Telegram**, selecciona su entidad de eventos y chats permitidos. Campos vacíos lo desactivan.

`/compra` presenta cantidades compactas: **1ud** → nombre sin prefijo, **2ud** → `2x nombre`, **1.4kg** → `1,4kg x nombre`. Conserva marcar/desmarcar y quitar con confirmación; ya no muestra IDs, contadores ni botones ±1. Si crece, se reparte automáticamente respetando el máximo de texto de Telegram (**4096 caracteres**) y el presupuesto conservador de la implementación (**100 botones por mensaje**), sin paginación manual. Los lotes `/comprar` procesan cada producto por separado: puede haber éxitos y errores parciales; **no son atómicos**. Consulta [BETA.md](BETA.md) y [Telegram](HA_TELEGRAM.md).

Para volver, apaga Pre-release, **selecciona e instala explícitamente la última integración estable** (referencia actual: **1.2.1**) y reinicia Core. Apagar el interruptor no realiza un downgrade. No hay rollback automático de datos: las compras realizadas permanecen en la misma app.

## Versión estable: dos piezas

| Pieza | Versión | Dónde se instala | Para qué sirve |
| --- | --- | --- | --- |
| **App Menú y Compra** | **1.1.1** | **Ajustes → Aplicaciones → Instalar aplicación**, añadiendo este repositorio | Interfaz web por Ingress y almacenamiento de menú, compra, catálogo y precios. Funciona sin Telegram. |
| **Integración Menú y Compra** | **1.2.1** | **Ajustes → Marketplace**, como repositorio personalizado de tipo **Integración** | Enlace automático de la app con las acciones de Home Assistant y, opcionalmente, tu bot Telegram existente. |

El Marketplace es el sucesor integrado de HACS desde Core 2026.11: **no hay que instalar el antiguo HACS**. Este proyecto se añade mediante su URL; no se presenta como aprobado ni incluido en el catálogo global. El Marketplace instala solo `custom_components/menu_compra`, **no instala la app**. Telegram ya viene integrado: no requiere ZIP, blueprint ni automatización.

## Empezar en estable: instalación nueva

Necesitas Home Assistant OS, acceso de administrador e Internet para instalar. Para la integración, **Core 2026.11.1 o posterior**.

1. En la **tienda de aplicaciones → ⋮ → Repositorios**, añade `https://github.com/JLInF97/menu-compra-ha`. [Añadir repositorio de apps](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FJLInF97%2Fmenu-compra-ha).
2. Instala e inicia la **app 1.1.1**. Revisa su registro, activa **Mostrar en la barra lateral** y abre la interfaz web.
3. Para enlazar con HA, ve a **Ajustes → Marketplace → Añadir desde enlace** (*Add from link*). Añade la misma URL, con tipo **Integración** si se solicita, e instala la **integración 1.2.1**. El Marketplace te pedirá conectar GitHub si aún no lo has hecho. [Abrir el repositorio en Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=JLInF97&repository=menu-compra-ha&category=integration).
4. **Reinicia Home Assistant Core**, no solo la app. Comprueba **Menú y Compra** en **Ajustes → Dispositivos y servicios**: la app 1.1.1 enlaza automáticamente, **sin introducir URL ni copiar claves**. Si hay varias instalaciones, elige la correcta.
5. **Solo si quieres Telegram:** abre **Menú y Compra → Configurar → Telegram**, elige la entidad de eventos de tu **Telegram Bot existente** e indica sus **chats permitidos**. Al guardar se activa la escucha nativa; dejar los campos vacíos la desactiva. No se crea otro bot, no se autorizan chats automáticamente ni se importa un blueprint. [Comandos y seguridad](HA_TELEGRAM.md).

**¿Ya lo usabas?** Desde app **1.1.0**/integración **1.2.0** o anteriores: **copia Supervisor + exportación JSON → integración 1.2.1 → reinicio de Core → actualizar la misma app estable a 1.1.1**, sin desinstalar ni cambiar slug, claves o ID de entrada. Mantén Marketplace en estable y **Pre-release apagado** para evitar futuras betas; apagarlo no instala por sí solo otra versión. [Actualización y adopción por Marketplace](INSTALACION.md#actualizar).

**¿Vienes de la antigua app Beta 1.1.1b1 / integración 1.2.1b1?** No son esta beta. No añadas `https://github.com/JLInF97/menu-compra-ha#beta` para probar 1.3.0b1: crea otra identidad y datos. Si ya la usas, sigue el [paso seguro a estable](INSTALACION.md#pasar-de-la-app-beta-a-estable). La integración sigue admitiendo esa app antigua, sin actualizar su rama ni su prerelease. No hay fusión, sincronización ni rollback automático de datos. [Guía histórica archivada](https://github.com/JLInF97/menu-compra-ha/blob/v1.2.1b1/BETA.md).

## Uso y documentación

- Planifica varios platos por comida/cena y añade productos a la compra sin preparar recetas.
- Compra por nombre: una coincidencia se selecciona, varias requieren elegir y un producto nuevo se crea al confirmar. Catálogo, precios y lista permanecen sincronizados.
- Comparte menú y compra entre usuarios de HA, exporta JSON y conserva copias de seguridad. Todos los usuarios con acceso modifican los mismos datos; no hay listas privadas ni permisos propios.

| Guía | Contenido |
| --- | --- |
| [INSTALACION.md](INSTALACION.md) | Instalación nueva, adopción por Marketplace, actualizaciones, paso desde Beta, migración local/repositorio, ZIP y recuperación. |
| [BETA.md](BETA.md) | Beta actual solo de integración, opt-in y regreso a estable; archivo de la antigua app Beta. |
| [PUBLICAR.md](PUBLICAR.md) | CLI pública del propietario: preparar y publicar la promoción estable tras probar la beta. |
| [Guía de uso y copias](menu_compra/DOCS.md) | Funciones de la interfaz, datos compartidos, persistencia y restauración. |
| [Home Assistant y Telegram](HA_TELEGRAM.md) | Telegram nativo, chats, comandos, acciones y seguridad; anexo histórico del blueprint. |
| [Enlace automático](ENLACE_AUTOMATICO.md) | Descubrimiento, estados y configuración manual avanzada. |
| [PRUEBAS.md](PRUEBAS.md) · [VERIFICACION.md](VERIFICACION.md) | Procedimientos reproducibles y evidencias con sus límites. |
| [Cambios de la app](menu_compra/CHANGELOG.md) · [Cambios de la integración](custom_components/menu_compra/CHANGELOG.md) · [Releases](https://github.com/JLInF97/menu-compra-ha/releases) | Historial y paquetes disponibles. |

Las versiones de app e integración son independientes. Consulta la disponibilidad y notas de la versión concreta en Releases; esta guía no certifica una publicación ni una CI nueva. La beta se publica como prerelease sin cambiar latest estable; sus assets son integración, fuentes y SHA256, **no un instalador nuevo de app**. La CI puede construir también la app intacta para regresión. Consulta [GitHub Actions](https://github.com/JLInF97/menu-compra-ha/actions) para las pruebas de cada commit y [VERIFICACION.md](VERIFICACION.md) para su alcance: las fixtures y la CI no sustituyen la comprobación en un Home Assistant real.

[Repositorio](https://github.com/JLInF97/menu-compra-ha) · [Licencia MIT](LICENSE), copyright Jesús.
