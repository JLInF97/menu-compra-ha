# Menú y Compra para Home Assistant · BETA opt-in

> **Rama `beta`: app 1.1.1b1 e integración 1.2.1b1. Canal de pruebas voluntario; consulta la release y su CI.** Sigue **[BETA.md](BETA.md)**: copia Supervisor + JSON → integración beta primero → reinicio de Core → nueva app desde `https://github.com/JLInF97/menu-compra-ha#beta` → restaurar una copia JSON solo en Beta. No cambies Core a beta.
>
> La app Beta tiene identidad, `/data`, origen, clave y entrada propios; la integración beta actualiza un único dominio Core y afecta también a la entrada estable. **Beta SIN chats por defecto**: no autorices la misma entidad de bot y chats en ambas entradas simultáneamente. No hay DB compartida, sincronización ni rollback automático de datos. Para salir, instala explícitamente la integración estable y reinicia: apagar Pre-release no hace downgrade. **`main`/latest estables permanecen en app 1.1.0 e integración 1.2.0.**

<img src="menu_compra/icon.png" alt="Icono de Menú y Compra" width="96" height="96">

Menú semanal, lista de la compra compartida y catálogo con precios por marca, en castellano. Los datos se guardan en tu Home Assistant OS, en una única base SQLite; sin cuentas propias de la app ni servicios de IA.

## Referencia del canal estable: dos piezas

| Pieza | Versión | Dónde se instala | Para qué sirve |
| --- | --- | --- | --- |
| **App Menú y Compra** | **1.1.0** | **Ajustes → Aplicaciones → Instalar aplicación**, añadiendo este repositorio | Interfaz web por Ingress y almacenamiento de menú, compra, catálogo y precios. Funciona sin Telegram. |
| **Integración Menú y Compra** | **1.2.0** | **Ajustes → Marketplace**, como repositorio personalizado de tipo **Integración** | Enlace automático de la app con las acciones de Home Assistant y, opcionalmente, tu bot Telegram existente. |

El Marketplace es el sucesor integrado de HACS desde Core 2026.11: **no hay que instalar el antiguo HACS**. Este proyecto se añade mediante su URL; no se presenta como aprobado ni incluido en el catálogo global. El Marketplace instala solo `custom_components/menu_compra`, **no instala la app**. Telegram ya viene integrado: no requiere ZIP, blueprint ni automatización.

## Empezar en estable: instalación nueva

Necesitas Home Assistant OS, acceso de administrador e Internet para instalar. Para la integración, **Core 2026.11.1 o posterior**.

1. En la **tienda de aplicaciones → ⋮ → Repositorios**, añade `https://github.com/JLInF97/menu-compra-ha`. [Añadir repositorio de apps](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FJLInF97%2Fmenu-compra-ha).
2. Instala e inicia la **app 1.1.0**. Revisa su registro, activa **Mostrar en la barra lateral** y abre la interfaz web.
3. Para enlazar con HA, ve a **Ajustes → Marketplace → Añadir desde enlace** (*Add from link*). Añade la misma URL, con tipo **Integración** si se solicita, e instala la **integración 1.2.0**. El Marketplace te pedirá conectar GitHub si aún no lo has hecho. [Abrir el repositorio en Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=JLInF97&repository=menu-compra-ha&category=integration).
4. **Reinicia Home Assistant Core**, no solo la app. Comprueba **Menú y Compra** en **Ajustes → Dispositivos y servicios**: la app 1.1.0 enlaza automáticamente, **sin introducir URL ni copiar claves**. Si hay varias instalaciones, elige la correcta.
5. **Solo si quieres Telegram:** abre **Menú y Compra → Configurar → Telegram**, elige la entidad de eventos de tu **Telegram Bot existente** e indica sus **chats permitidos**. Al guardar se activa la escucha nativa; dejar los campos vacíos la desactiva. No se crea otro bot, no se autorizan chats automáticamente ni se importa un blueprint. [Comandos y seguridad](HA_TELEGRAM.md).

**¿Ya lo usabas?** Si tienes la app **1.1.0**, no necesita actualización para usar la integración **1.2.0**. Con entidad y chats ya autorizados, Telegram arranca automáticamente tras reiniciar Core; desactiva solo tu antigua automatización Telegram de Menú y Compra, nunca las de otros usos. Desde **1.0.0**, el orden es **integración → reinicio de Core → actualización de la misma app**. Una copia manual del componente puede pasar a gestión por Marketplace sin borrar la entrada ni los datos. [Instalación, actualización, ZIP, migración y diagnóstico](INSTALACION.md).

## Uso y documentación

- Planifica varios platos por comida/cena y añade productos a la compra sin preparar recetas.
- Compra por nombre: una coincidencia se selecciona, varias requieren elegir y un producto nuevo se crea al confirmar. Catálogo, precios y lista permanecen sincronizados.
- Comparte menú y compra entre usuarios de HA, exporta JSON y conserva copias de seguridad. Todos los usuarios con acceso modifican los mismos datos; no hay listas privadas ni permisos propios.

| Guía | Contenido |
| --- | --- |
| [BETA.md](BETA.md) | Opt-in app 1.1.1b1/integración 1.2.1b1, aislamiento, copias, Telegram y vuelta explícita a estable. Consulta la release y su CI. |
| [INSTALACION.md](INSTALACION.md) | Instalación nueva, adopción por Marketplace, actualizaciones, migración local/repositorio, ZIP y recuperación. |
| [Guía de uso y copias](menu_compra/DOCS.md) | Funciones de la interfaz, datos compartidos, persistencia y restauración. |
| [Home Assistant y Telegram](HA_TELEGRAM.md) | Telegram nativo, chats, comandos, acciones y seguridad; anexo histórico del blueprint. |
| [Enlace automático](ENLACE_AUTOMATICO.md) | Descubrimiento, estados y configuración manual avanzada. |
| [PRUEBAS.md](PRUEBAS.md) · [VERIFICACION.md](VERIFICACION.md) | Procedimientos reproducibles y evidencias con sus límites. |
| [Cambios de la app](menu_compra/CHANGELOG.md) · [Cambios de la integración](custom_components/menu_compra/CHANGELOG.md) · [Releases](https://github.com/JLInF97/menu-compra-ha/releases) | Historial y paquetes disponibles. |

Las versiones de app e integración son independientes. Consulta [GitHub Actions](https://github.com/JLInF97/menu-compra-ha/actions) para las pruebas de cada commit y [VERIFICACION.md](VERIFICACION.md) para su alcance: las fixtures y la CI no sustituyen la comprobación en un Home Assistant real.

[Repositorio](https://github.com/JLInF97/menu-compra-ha) · [Licencia MIT](LICENSE), copyright Jesús.
