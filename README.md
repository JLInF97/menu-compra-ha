# Menú y Compra para Home Assistant

**App estable 1.1.1 · integración estable 1.2.1.** «Supermercado» pasa a **«Marca» solo en la presentación**: sin migración; se conservan claves `supermarket*`, IDs y valores. Las entradas por origen mantienen el comportamiento de la beta.

<img src="menu_compra/icon.png" alt="Icono de Menú y Compra" width="96" height="96">

Menú semanal, lista de la compra compartida y catálogo con precios por marca, en castellano. Los datos se guardan en tu Home Assistant OS, en una única base SQLite; sin cuentas propias de la app ni servicios de IA.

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

**¿Vienes de la app Beta instalada desde `https://github.com/JLInF97/menu-compra-ha#beta`?** No cambia su identidad a estable ni comparte datos: sigue el [paso seguro a estable](INSTALACION.md#pasar-de-la-app-beta-a-estable). La integración 1.2.1 sigue admitiendo app Beta 1.1.1b1, que queda como versión antigua sin actualizar su rama ni su prerelease. No hay fusión, sincronización ni rollback automático de datos.

## Uso y documentación

- Planifica varios platos por comida/cena y añade productos a la compra sin preparar recetas.
- Compra por nombre: una coincidencia se selecciona, varias requieren elegir y un producto nuevo se crea al confirmar. Catálogo, precios y lista permanecen sincronizados.
- Comparte menú y compra entre usuarios de HA, exporta JSON y conserva copias de seguridad. Todos los usuarios con acceso modifican los mismos datos; no hay listas privadas ni permisos propios.

| Guía | Contenido |
| --- | --- |
| [INSTALACION.md](INSTALACION.md) | Instalación nueva, adopción por Marketplace, actualizaciones, paso desde Beta, migración local/repositorio, ZIP y recuperación. |
| [BETA.md](BETA.md) | Guía histórica de app 1.1.1b1/integración 1.2.1b1, aislamiento y paso a estable. |
| [Guía de uso y copias](menu_compra/DOCS.md) | Funciones de la interfaz, datos compartidos, persistencia y restauración. |
| [Home Assistant y Telegram](HA_TELEGRAM.md) | Telegram nativo, chats, comandos, acciones y seguridad; anexo histórico del blueprint. |
| [Enlace automático](ENLACE_AUTOMATICO.md) | Descubrimiento, estados y configuración manual avanzada. |
| [PRUEBAS.md](PRUEBAS.md) · [VERIFICACION.md](VERIFICACION.md) | Procedimientos reproducibles y evidencias con sus límites. |
| [Cambios de la app](menu_compra/CHANGELOG.md) · [Cambios de la integración](custom_components/menu_compra/CHANGELOG.md) · [Releases](https://github.com/JLInF97/menu-compra-ha/releases) | Historial y paquetes disponibles. |

Las versiones de app e integración son independientes. Consulta la disponibilidad y notas de la versión concreta en Releases; esta guía no certifica una publicación ni una CI nueva. Consulta [GitHub Actions](https://github.com/JLInF97/menu-compra-ha/actions) para las pruebas de cada commit y [VERIFICACION.md](VERIFICACION.md) para su alcance: las fixtures y la CI no sustituyen la comprobación en un Home Assistant real.

[Repositorio](https://github.com/JLInF97/menu-compra-ha) · [Licencia MIT](LICENSE), copyright Jesús.
