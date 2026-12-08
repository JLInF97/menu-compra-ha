# Menú y Compra · 1.1.2 estable

**App estable 1.1.2 · integración estable 1.3.0.**

## Instalar o actualizar la entrega estable

1. Copia completa Supervisor/HA y exportación JSON de cada app; pausa Telegram y espera acciones en curso.
2. En Marketplace apaga Pre-release, selecciona e instala expresamente **1.3.0** y **reinicia Core**. Apagar el interruptor no instala otra versión por sí solo. La integración usa un único dominio `menu_compra`; admite la app anterior 1.1.1, la Beta 1.1.2b2 y la estable 1.1.2 durante la transición.
3. Actualiza la **misma app normal** a **1.1.2** desde `https://github.com/JLInF97/menu-compra-ha` sin `#beta`. Conserva slug `menu_compra`, `/data`, claves, ID de entrada y opciones. No desinstales ni recrees la entrada. Instalador local nuevo: `menu-compra-ha-1.1.2-instalar.zip`; copia `menu_compra/` completa, con Dockerfile y config.yaml juntos, a `/local_apps/menu_compra/` (antiguo `/addons/menu_compra/`), nunca ambas rutas.
4. Desde Beta, local u otro origen **no es actualización en el mismo sitio**: cada identidad tiene `/data`, origen, clave y entrada propios. Copia ambos lados y elige cuál conservar si cambiaron ambos. Restaurar una **COPIA del JSON elegido REEMPLAZA todo el destino, no mezcla**; no hay sincronización ni rollback automático. Verifica datos y entrada estable; detén Beta, desactiva su autoarranque y sólo su entrada antes de reactivar Telegram. Nunca la misma entidad/chats activos en dos entradas.

Sin cambios de BD, API ni UI funcional durante la promoción; se conservan SQLite 4, JSON 3 y bridge v1. Las dependencias, Dockerfile y el lock son exactamente los probados en la beta; exige CI nueva completa, incluidos contenedores amd64/arm64. No certifica una instalación física ni Telegram real. [Procedimiento público](https://github.com/JLInF97/menu-compra-ha/blob/main/PUBLICAR.md).

## Compra Telegram y reparación de producción

Sin ordinales visibles, IDs públicos, contadores, botones ±1 ni paginación manual. El tercer Marcar corresponde al tercer producto del snapshot, ligado a su identidad original. `/comprar` admite 20 productos separados por comas: validar todo antes de escribir; errores parciales, no atómico, sin reintentos automáticos. Botones de 10 minutos, un solo uso, actor/chat/bot/tema, deduplicación y confirmación de Quitar conservados.

FastAPI 0.162.5 y OpenTelemetry API 1.45.2: pin que evita el fallo con 1.46.0; lock completo de producción con hashes y SHA256SUMS para los paquetes. Sin cambios de esquema ni API. Las fixtures no certifican Core/Supervisor/Telegram reales.

<details>
<summary>Documentación beta original (histórica)</summary>

# Menú y Compra · 1.1.2b2 BETA opt-in

Menú semanal, compra compartida y precios por marca, en castellano. Acceso por **Ingress**, sin publicar puertos ni crear otra cuenta. **App 1.1.2b2 · integración 1.3.0b2**, con versiones independientes.

## Instalar

1. Añade `https://github.com/JLInF97/menu-compra-ha#beta` en **Ajustes → Aplicaciones → Instalar aplicación → ⋮ → Repositorios**. Instala e inicia **Menú y Compra (beta) 1.1.2b2**, revisa Registro, activa Mostrar en la barra lateral y abre Interfaz web.
2. Si quieres enlazar con HA, añade `https://github.com/JLInF97/menu-compra-ha` **sin `#beta`** en **Ajustes → Marketplace → Añadir desde enlace**, tipo **Integración**, activa **Pre-release** y selecciona expresamente **1.3.0b2**. El interruptor no instala una versión por sí solo. **Reinicia Home Assistant Core**. Requiere **Core 2026.11.1 o posterior**; Marketplace es el sucesor integrado de HACS: no instales el HACS antiguo.
3. Comprueba la entrada Menú y Compra y una lectura HA: conexión automática bajo Supervisor **sin URL ni clave que rellenar**. Con varias apps elige la instalación correcta; cada origen tiene su entrada y una nueva no hereda chats.
4. **Telegram opcional:** Configurar → Telegram en la entrada correcta; entidad de eventos de tu bot existente y chats permitidos. Al guardar se activa la escucha nativa; campos vacíos la desactivan. Telegram Bot también debe permitir el chat; un grupo autoriza a todos sus miembros. No necesita ZIP, blueprint, automatización ni otro receptor.

Marketplace instala solo `custom_components/menu_compra`, no la app. Se distribuye por enlace personalizado, sin afirmar aprobación en el catálogo global. La app no instala código en `/config`.

## Actualizar sin perder identidad

Esta beta incluye una reparación de producción: **FastAPI 0.162.5 + OpenTelemetry API 1.46.0 causan HTTP 500**. Se fija **OpenTelemetry API 1.45.2** y Docker instala el cierre transitivo completo `requirements.lock` con `--require-hashes`. UI gráfica, marca aprobada, datos, API y esquemas permanecen intactos salvo versión/pie/caché. La estable **app 1.1.1/integración 1.2.1 no se modifica ni publica**.

Para actualizar la misma Beta: **copia Supervisor + exportación JSON → integración beta 1.3.0b2 → reinicio de Core → MISMA app Beta 1.1.2b2**. Desde la app estable del repositorio, añadir `#beta` crea otra instalación, no la actualiza. La integración beta sustituye el único dominio Core también para entradas estables; no es una copia aislada.

No desinstales ni cambies el slug `menu_compra`, `/data`, claves o ID de entrada. Se conservan las opciones Telegram y el estado del bridge, incluido `enabled: false`; pulsa Activar solo si quieres enlazar. Puedes adoptar un componente manual con Marketplace en el mismo dominio, sin borrar carpeta, entrada, `.storage` ni datos. Desactiva solo la antigua automatización Telegram de Menú y Compra si existía, nunca las de otros usos. No se prometen reajustes automáticos de datos.

### Probar datos estables y volver desde Beta

La integración **1.3.0b2 admite apps 1.1.0, 1.1.1b1 y 1.1.1**, además de **1.1.2b2** y su futura promoción **1.1.2**. La app del canal `#beta` se actualiza a **1.1.2b2**, conservando slug. La app `#beta` **no cambia de identidad a estable**: base, `/data`, origen, clave y entrada son propios, sin sincronización, fusión ni rollback automático de datos.

Exporta Beta si quieres guardar cambios; copia también la estable, pausa Telegram de ambas entradas y espera las acciones en curso. Primero integración estable 1.2.1 y reinicio; después actualiza/instala app normal 1.1.1. Si trasladas datos, restaura en estable una **COPIA del JSON del origen elegido: REEMPLAZA todo el destino, no mezcla**, sobrescribiendo sus datos actuales. Si ambas bases cambiaron hay que decidir qué datos conservar. **Verifica primero** los datos y la entrada estable; detén Beta, deshabilita su autoarranque y **solo su entrada** antes de reactivar Telegram. Nunca dejes la misma entidad/chats activos en ambas: no confíes en la deduplicación entre entradas.

[Procedimiento completo de paso a estable](https://github.com/JLInF97/menu-compra-ha/blob/beta/INSTALACION.md#pasar-de-la-app-beta-a-estable) · [Historia beta](https://github.com/JLInF97/menu-compra-ha/blob/beta/BETA.md).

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

## ZIP local, copias y compatibilidad

Para regenerar el lock desde la raíz: `uv pip compile menu_compra/requirements.txt --generate-hashes --python-version 3.12 --universal --output-file menu_compra/requirements.lock`. Comprueba ruedas binarias Linux amd64/aarch64 y el smoke Docker antes de publicar; resolver dependencias no demuestra instalación Supervisor.

Consulta disponibilidad en [Releases](https://github.com/JLInF97/menu-compra-ha/releases): **`menu-compra-ha-1.1.2b2-instalar.zip`** para la app y **`menu-compra-ha-1.3.0b2-integracion.zip`** como alternativa manual del componente. Esta guía no certifica que se hayan publicado ni una CI nueva.

Copia `menu_compra/` **completa** del instalador a `/local_apps/menu_compra/` (Samba `local_apps`), o al antiguo `/addons/menu_compra/` (`addons`) si es lo que expone tu HA. No ambas rutas ni `/config`; `Dockerfile`, `config.yaml` y `requirements.lock` deben estar juntos y `run.sh` conservar LF. Busca actualizaciones en la tienda; para la misma app usa **Actualizar**, sin desinstalar. Un error «dockerfile is missing» requiere revisar el instalador, no reparar Supervisor.

Local y repositorio son instalaciones distintas con otro `/data`: cambiar de origen exige exportar/restaurar explícitamente y elegir entrada, no es una actualización. El JSON **reemplaza** datos y no contiene instalador, claves bridge ni opciones Telegram; protege también la copia completa Supervisor, que sí puede contener secretos.

«Supermercado» pasa a **«Marca» solo en la presentación**: sin migración; conserva claves API/JSON `supermarket*` (`supermarkets`, `supermarket_id`, `supermarket_name`), IDs y valores. SQLite **4**, JSON **3** y bridge **v1** siguen iguales. Las entradas por origen mantienen el comportamiento de la beta.

Empaquetada para `amd64` y `aarch64`, con `python:3.12-slim`. Sin puertos publicados, red del anfitrión ni permisos API ampliados. `panel_admin: false` permite el panel a no administradores, pero todos comparten y pueden modificar/restaurar los mismos datos. `announced` solo acredita anuncio aceptado por Supervisor: comprueba también la entrada y una lectura.

[Instalación y recuperación](https://github.com/JLInF97/menu-compra-ha/blob/beta/INSTALACION.md) · [Enlace automático](https://github.com/JLInF97/menu-compra-ha/blob/beta/ENLACE_AUTOMATICO.md) · [Telegram](https://github.com/JLInF97/menu-compra-ha/blob/beta/HA_TELEGRAM.md) · [Guía de uso y copias](https://github.com/JLInF97/menu-compra-ha/blob/beta/menu_compra/DOCS.md) · [Comprobaciones y límites](https://github.com/JLInF97/menu-compra-ha/blob/beta/menu_compra/DOCS.md#comprobaciones-y-límites).

Los enlaces a las guías raíz son absolutos para funcionar desde el ZIP de la app. Consulta la release concreta y su commit en [Actions](https://github.com/JLInF97/menu-compra-ha/actions); las evidencias históricas no certifican esta entrega ni una instalación real Core/Supervisor/Telegram o hardware aarch64.

[Repositorio](https://github.com/JLInF97/menu-compra-ha) · [Licencia MIT](https://github.com/JLInF97/menu-compra-ha/blob/beta/LICENSE), copyright Jesús.

</details>
