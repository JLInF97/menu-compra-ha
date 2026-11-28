# Menú y Compra

**App 1.1.0 para Home Assistant OS.** Menú semanal, compra compartida y precios por supermercado, en castellano. Se abre por **Ingress**, sin publicar puertos ni crear otra cuenta.

## Instalar: app e integración son piezas distintas

| Pieza | Versión | Instalación |
| --- | --- | --- |
| **App** | **1.1.0** | Tienda de aplicaciones, repositorio `https://github.com/JLInF97/menu-compra-ha`, o esta carpeta completa como app local. |
| **Integración HA**, opcional para la interfaz web | **1.2.0** | **Ajustes → Marketplace → Añadir desde enlace**, misma URL, tipo **Integración**; después **reinicia Core**. Requiere Core 2026.11.1 o posterior. |

En una instalación nueva, inicia primero la app y después instala la integración y reinicia Core. La app 1.1.0 enlaza automáticamente bajo Supervisor, **sin URL ni clave que rellenar**. Marketplace es el sucesor integrado de HACS: no instales el HACS antiguo en Core 2026.11. El repositorio se añade por URL, no se presenta como incluido ni aprobado en el catálogo global.

Marketplace instala solo `custom_components/menu_compra`: **no descarga la app**. Telegram es opcional y viene integrado, sin ZIP, blueprint ni automatización: en **Menú y Compra → Configurar → Telegram**, elige la entidad de eventos de tu bot HA existente y autoriza los IDs de chats. La escucha se activa al guardar; vaciar los campos la desactiva. No se crea otro bot ni otro receptor, ni se autorizan grupos automáticamente. Telegram Bot también debe permitir esos chats; autorizar un grupo permite comandos a todos sus miembros.

**[Guía de instalación y actualización](https://github.com/JLInF97/menu-compra-ha/blob/main/INSTALACION.md)** · [Enlace automático](https://github.com/JLInF97/menu-compra-ha/blob/main/ENLACE_AUTOMATICO.md) · [Telegram y acciones](https://github.com/JLInF97/menu-compra-ha/blob/main/HA_TELEGRAM.md).

## Funciones

- Planifica comidas y cenas con varios platos independientes en cada franja.
- Añade a la compra desde el enlace subrayado bajo el nombre del plato al crearlo o editarlo. No hay botones de compra permanentes en las tarjetas.
- Escribe el producto y confirma: si hay una coincidencia se selecciona sola; si hay varias eliges; si no existe se crea automáticamente a precio 0 y sin categoría o tienda específicas.
- Lista móvil limpia, agrupada, con congelados al final y contador comprados/total; controles −/+ y botón flotante para añadir, sin panel de pendientes, notas ni menú Cantidad.
- Precio, supermercado, categoría y unidad se actualizan en la compra al editar el producto, sin perder cantidad ni estado comprado.
- Gestión de categorías y tiendas en ajustes; borrado definitivo de productos e historial con confirmación; Limpiar todos solo vacía la compra.
- Navegación móvil fija abajo, platos con letra más grande, menú sin subtítulo ni recuentos y versión en el pie.
- El área visible del iframe se recalcula para no dejar navegación y FAB bajo el banner de Home Assistant; incluye recortes de contenedores y Shadow DOM.
- Nombres de productos más legibles, controles de cantidad compactos y precios del catálogo más discretos.
- Categoría y tienda «Sin especificar» siempre protegidas; badge de productos pendientes de clasificar.
- Toques en nombres para editar y alta directa de 1 unidad desde «+ A la lista» del catálogo.
- Duplica los platos de una semana a la siguiente sin borrar lo que ya exista ni repetir platos ya copiados.
- Guarda productos y precios por supermercado, por unidad, kg o litro; consulta su historial.
- Comparte la misma base de datos entre los usuarios que acceden a la app. No hay listas privadas ni permisos diferenciados dentro de ella.
- Exporta e importa tus datos en JSON y conserva copias con Home Assistant.

Los datos se guardan en SQLite en `/data/menu_compra.sqlite3`. No hay productos ni precios de ejemplo: introduce tus datos reales. No utiliza servicios externos durante su funcionamiento normal; la instalación sí necesita descargar la imagen base y las dependencias.

## Si usas este ZIP como app local

Usa **`menu-compra-ha-1.1.0-instalar.zip`** y copia **`menu_compra/` completa** a `/local_apps/menu_compra/` (Samba `local_apps`), o al antiguo `/addons/menu_compra/` (`addons`) si es el directorio que expone tu instalación. No la copies a `/config`, no copies solo `app/` y no dupliques ambas rutas. **`Dockerfile` y `config.yaml` deben estar juntos**; `run.sh` conserva finales LF.

En **Ajustes → Aplicaciones → Instalar aplicación → ⋮ → Buscar/Comprobar actualizaciones**, refresca la tienda. Instala Menú y Compra, pulsa **Iniciar**, revisa **Registro**, activa **Mostrar en la barra lateral** y abre **Interfaz web**. En versiones anteriores la tienda se llama Complementos/Tienda de complementos. La construcción local necesita Internet para obtener la imagen base y dependencias.

Para el componente HA, la alternativa manual a Marketplace es **`menu-compra-ha-1.2.0-integracion.zip`**, no el ZIP de la app. [Rutas y pasos de ambos ZIP](https://github.com/JLInF97/menu-compra-ha/blob/main/INSTALACION.md#alternativa-manual-con-zip).

## Actualizaciones y datos existentes

- **Ya usas app 1.1.0:** no necesita actualización; instala/actualiza únicamente la integración 1.2.0 y reinicia Core.
- **Desde 1.0.0:** haz copias; primero integración 1.2.0, después reinicio de Core y finalmente la misma app a 1.1.0. No desinstales, no cambies su slug ni borres `/data`, claves, entrada o automatización.
- **Telegram ya autorizado en 1.1.x:** al actualizar el componente y reiniciar Core se activa la escucha nativa con las opciones conservadas. Desactiva solo la antigua automatización Telegram de Menú y Compra, nunca las de otros usos del bot. El blueprint y `telegram_update` quedan por compatibilidad, con router y deduplicación compartidos.
- **Componente manual → Marketplace:** conserva la carpeta y el dominio `menu_compra`; adopta su gestión sin borrar primero el componente, `.storage`, la base ni la entrada existente.
- **App local → app del repositorio:** son apps distintas, con identificadores y **dos `/data` separados**. No es una actualización: exporta/restaura y elige explícitamente qué app enlazar. No se trasladan datos ni credenciales automáticamente.

Una app nueva activa el enlace al arrancar bajo Supervisor. Una actualización conserva clave y estado anterior: si estaba desactivado, pulsa **Activar** en Datos y ajustes solo si deseas usarlo. `announced` solo confirma anuncio aceptado por Supervisor; comprueba también la entrada en Dispositivos y servicios y una lectura. Con varias apps debes elegir, nunca se toma una arbitrariamente. Si falta Core/componente, hay reintentos sin bloquear la interfaz ni cambiar la clave. El modo manual solo está en **Configuración manual avanzada**, para Docker/desarrollo/casos especiales.

## Compatibilidad y límites

Empaquetada para `amd64` y `aarch64`, con `python:3.12-slim`. Acceso web por Ingress; descubrimiento Supervisor sin permisos ampliados `hassio_api`/`homeassistant_api`, red del anfitrión ni puertos publicados. `panel_admin: false` permite mostrar el panel a usuarios no administradores; todos comparten y pueden modificar los mismos datos, incluidas las restauraciones.

La versión 0.2.0 corrigió el ZIP 0.1.0 que omitía `Dockerfile`; no hace falta reparar Supervisor por ese defecto de empaquetado. La [CI de 1.1.0](https://github.com/JLInF97/menu-compra-ha/actions/runs/45472915668) es histórica, no una CI nueva de 1.2.0 ni una validación en Core/Supervisor/Telegram real. La confirmación manual histórica de 1.0.0 no verifica el enlace automático ni hardware aarch64. [Comprobaciones y límites](https://github.com/JLInF97/menu-compra-ha/blob/main/menu_compra/DOCS.md#comprobaciones-y-límites).

[Guía de uso y copias](https://github.com/JLInF97/menu-compra-ha/blob/main/menu_compra/DOCS.md) · [Repositorio](https://github.com/JLInF97/menu-compra-ha) · [Releases](https://github.com/JLInF97/menu-compra-ha/releases) · [Licencia MIT](https://github.com/JLInF97/menu-compra-ha/blob/main/LICENSE).
