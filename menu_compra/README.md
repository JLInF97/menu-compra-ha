# Menú y Compra · BETA 1.1.1b1

**Canal BETA opt-in · App 1.1.1b1 · Integración 1.2.1b1 · Pendiente de validación y publicación.** Menú semanal, compra compartida y precios por marca, en castellano. Se abre por **Ingress**, sin publicar puertos ni crear otra cuenta.

**[BETA.md: guía completa, copias, Telegram y vuelta a estable](https://github.com/JLInF97/menu-compra-ha/blob/beta/BETA.md)**. Este enlace es absoluto para funcionar también desde el ZIP de la app. Las estables **app 1.1.0/integración 1.2.0** siguen en `main`/latest, sin modificar sus entregas históricas. No cambies Home Assistant Core al canal beta.

## Instalar la beta: integración primero, nueva app después

| Pieza | Versión | Instalación |
| --- | --- | --- |
| **Integración HA beta** | **1.2.1b1** | Marketplace: repositorio `https://github.com/JLInF97/menu-compra-ha`, tipo **Integración**, release prerelease `v1.2.1b1`; después **reinicia Core**. Requiere Core 2026.11.1 o posterior. |
| **App Beta** | **1.1.1b1** | Tienda de apps: repositorio `https://github.com/JLInF97/menu-compra-ha#beta`, instalar como **otra app**, marcada Beta. |

1. Crea una **copia Supervisor/HA** con la app estable y la configuración de la integración, y **exporta JSON de la estable**. Conserva el original fuera de HA y usa una copia para probar.
2. **Primero instala la integración beta**. En **Ajustes → Dispositivos y servicios → Marketplace → dispositivo del repositorio**, **habilita la entidad Pre-release** (deshabilitada por defecto) y **después enciende su interruptor**. Selecciona **1.2.1b1** y **reinicia Core**. Marketplace es el sucesor integrado de HACS: no instales el HACS antiguo en Core actual. La entrega prevista usa `prerelease: true`, `make_latest: false`; descarga las fuentes del tag `v1.2.1b1` con `zip_release: false`, no el ZIP manual.
3. **Después añade el repositorio de apps terminado en `#beta`**, instala e inicia la nueva app marcada Beta y restaura **solo en ella una COPIA del JSON estable**. No actualices ni desinstales la estable. Verifica los datos en Ingress.
4. Comprueba el bridge y la **entrada propios de Beta**, seleccionando explícitamente la instalación si se solicita. El enlace normal bajo Supervisor es automático, **sin URL ni clave que rellenar**; no reutilices las de la estable. Confirma una lectura con el `config_entry_id` Beta.

**La app Beta tiene identidad, `/data`, base de datos, origen y clave propios**. No comparte base ni sincroniza cambios con la estable. La integración beta, en cambio, actualiza el **único dominio `custom_components/menu_compra` de Core y afecta también a la entrada estable**: no es un segundo componente aislado. Marketplace no instala la app ni implica aprobación en el catálogo global.

**Beta SIN chats por defecto.** No asignes la misma entidad de bot y los mismos chats a estable y Beta simultáneamente: podrían escribir ambas. Si pruebas Telegram, pausa **solo Telegram estable desde Configurar → Telegram**, guardando sus opciones y vaciando campos, o usa otro chat de prueba. No borres automatizaciones ajenas ni crees otro receptor. Telegram Bot también debe permitir el chat; un grupo autoriza a todos sus miembros. No necesita ZIP, blueprint ni automatización nueva.

**Para volver a estable:** exporta Beta si quieres guardar cambios, desactiva su Telegram y **detén Beta antes de reactivar chats estables**. Apaga Pre-release e **instala explícitamente la última integración estable** (base: **1.2.0**) y **reinicia Core**: apagar el interruptor no hace downgrade. La app estable 1.1.0 conserva sus datos, **sin los cambios de las pruebas**; no hay rollback automático ni fusión de datos.

**[Guía beta](https://github.com/JLInF97/menu-compra-ha/blob/beta/BETA.md)** · [Instalación estable](https://github.com/JLInF97/menu-compra-ha/blob/main/INSTALACION.md) · [Enlace automático beta](https://github.com/JLInF97/menu-compra-ha/blob/beta/ENLACE_AUTOMATICO.md) · [Telegram y acciones beta](https://github.com/JLInF97/menu-compra-ha/blob/beta/HA_TELEGRAM.md).

## Funciones

- Planifica comidas y cenas con varios platos independientes en cada franja.
- Añade a la compra desde el enlace subrayado bajo el nombre del plato al crearlo o editarlo. No hay botones de compra permanentes en las tarjetas.
- Escribe el producto y confirma: si hay una coincidencia se selecciona sola; si hay varias eliges; si no existe se crea automáticamente a precio 0 y sin categoría o marca específicas.
- Lista móvil limpia, agrupada, con congelados al final y contador comprados/total; controles −/+ y botón flotante para añadir, sin panel de pendientes, notas ni menú Cantidad.
- Precio, marca, categoría y unidad se actualizan en la compra al editar el producto, sin perder cantidad ni estado comprado.
- Gestión de categorías y marcas en ajustes; borrado definitivo de productos e historial con confirmación; Limpiar todos solo vacía la compra.
- Navegación móvil fija abajo, platos con letra más grande, menú sin subtítulo ni recuentos y versión en el pie.
- El área visible del iframe se recalcula para no dejar navegación y FAB bajo el banner de Home Assistant; incluye recortes de contenedores y Shadow DOM.
- Nombres de productos más legibles, controles de cantidad compactos y precios del catálogo más discretos.
- Categoría y marca «Sin especificar» siempre protegidas; badge de productos pendientes de clasificar.
- Toques en nombres para editar y alta directa de 1 unidad desde «+ A la lista» del catálogo.
- Duplica los platos de una semana a la siguiente sin borrar lo que ya exista ni repetir platos ya copiados.
- Guarda productos y precios por marca, por unidad, kg o litro; consulta su historial.
- Comparte la misma base de datos entre los usuarios que acceden a la app. No hay listas privadas ni permisos diferenciados dentro de ella.
- Exporta e importa tus datos en JSON y conserva copias con Home Assistant.

Los datos se guardan en SQLite en `/data/menu_compra.sqlite3`. No hay productos ni precios de ejemplo: introduce tus datos reales. No utiliza servicios externos durante su funcionamiento normal; la instalación sí necesita descargar la imagen base y las dependencias.

## Referencia estable: ZIP local y actualizaciones (no es el opt-in beta)

Los pasos siguientes son para la **app estable 1.1.0**, no para instalar Beta sobre ella. No copies el código beta en la carpeta local estable ni esperes convertir su identidad o compartir `/data`. Para probar Beta usa el repositorio `#beta` y la guía anterior.

Usa **`menu-compra-ha-1.1.0-instalar.zip`** y copia **`menu_compra/` completa** a `/local_apps/menu_compra/` (Samba `local_apps`), o al antiguo `/addons/menu_compra/` (`addons`) si es el directorio que expone tu instalación. No la copies a `/config`, no copies solo `app/` y no dupliques ambas rutas. **`Dockerfile` y `config.yaml` deben estar juntos**; `run.sh` conserva finales LF.

En **Ajustes → Aplicaciones → Instalar aplicación → ⋮ → Buscar/Comprobar actualizaciones**, refresca la tienda. Instala Menú y Compra, pulsa **Iniciar**, revisa **Registro**, activa **Mostrar en la barra lateral** y abre **Interfaz web**. En versiones anteriores la tienda se llama Complementos/Tienda de complementos. La construcción local necesita Internet para obtener la imagen base y dependencias.

Para el componente HA, la alternativa manual a Marketplace es **`menu-compra-ha-1.2.0-integracion.zip`**, no el ZIP de la app. [Rutas y pasos de ambos ZIP](https://github.com/JLInF97/menu-compra-ha/blob/main/INSTALACION.md#alternativa-manual-con-zip).

### Actualizaciones estables y datos existentes

- **Ya usas app 1.1.0:** no necesita actualización; instala/actualiza únicamente la integración 1.2.0 y reinicia Core.
- **Desde 1.0.0:** haz copias; primero integración 1.2.0, después reinicio de Core y finalmente la misma app a 1.1.0. No desinstales, no cambies su slug ni borres `/data`, claves, entrada o automatización.
- **Telegram ya autorizado en 1.1.x:** al actualizar el componente y reiniciar Core se activa la escucha nativa con las opciones conservadas. Desactiva solo la antigua automatización Telegram de Menú y Compra, nunca las de otros usos del bot. El blueprint y `telegram_update` quedan por compatibilidad, con router y deduplicación compartidos.
- **Componente manual → Marketplace:** conserva la carpeta y el dominio `menu_compra`; adopta su gestión sin borrar primero el componente, `.storage`, la base ni la entrada existente.
- **App local → app del repositorio:** son apps distintas, con identificadores y **dos `/data` separados**. No es una actualización: exporta/restaura y elige explícitamente qué app enlazar. No se trasladan datos ni credenciales automáticamente.

Una app nueva activa el enlace al arrancar bajo Supervisor. Una actualización conserva clave y estado anterior: si estaba desactivado, pulsa **Activar** en Datos y ajustes solo si deseas usarlo. `announced` solo confirma anuncio aceptado por Supervisor; comprueba también la entrada en Dispositivos y servicios y una lectura. Con varias apps debes elegir, nunca se toma una arbitrariamente. Si falta Core/componente, hay reintentos sin bloquear la interfaz ni cambiar la clave. El modo manual solo está en **Configuración manual avanzada**, para Docker/desarrollo/casos especiales.

## Compatibilidad y límites

En esta beta, «Supermercado» pasa a llamarse **Marca** solo en los textos visibles: sin migración ni cambios de datos/API, se conservan las claves `supermarket*` (como `supermarkets`, `supermarket_id`, `supermarket_name`), SQLite 4, JSON 3 y bridge v1. La publicación y validación de 1.1.1b1/1.2.1b1 siguen pendientes; la CI histórica no las acredita.

Empaquetada para `amd64` y `aarch64`, con `python:3.12-slim`. Acceso web por Ingress; descubrimiento Supervisor sin permisos ampliados `hassio_api`/`homeassistant_api`, red del anfitrión ni puertos publicados. `panel_admin: false` permite mostrar el panel a usuarios no administradores; todos comparten y pueden modificar los mismos datos, incluidas las restauraciones.

La versión 0.2.0 corrigió el ZIP 0.1.0 que omitía `Dockerfile`; no hace falta reparar Supervisor por ese defecto de empaquetado. La [CI de 1.1.0](https://github.com/JLInF97/menu-compra-ha/actions/runs/45472915668) es histórica, no una CI nueva de 1.2.0 ni una validación en Core/Supervisor/Telegram real. La confirmación manual histórica de 1.0.0 no verifica el enlace automático ni hardware aarch64. [Comprobaciones y límites](https://github.com/JLInF97/menu-compra-ha/blob/main/menu_compra/DOCS.md#comprobaciones-y-límites).

[Guía de uso y copias](https://github.com/JLInF97/menu-compra-ha/blob/beta/menu_compra/DOCS.md) · [Repositorio](https://github.com/JLInF97/menu-compra-ha) · [Releases](https://github.com/JLInF97/menu-compra-ha/releases) · [Licencia MIT](https://github.com/JLInF97/menu-compra-ha/blob/main/LICENSE).
