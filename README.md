# Menú y Compra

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

# Menú y Compra para Home Assistant

**Alcance de 1.3.0b3:** recupera `#n` en la lista de Telegram y en `Marcar #n`/`Desmarcar #n`; `Quitar` queda sin número. Solo actualiza la integración: no cambia la app, su instalador ni la rama Supervisor `beta`.

**Beta: integración 1.3.0b3 · app Beta 1.1.2b2 opcional.** Telegram incorpora compra compacta y varios productos separados por comas; puedes probarlo con tu **app normal estable 1.1.1 ya funcionando, sin actualizarla**. La app Beta corrige el empaquetado y las dependencias de producción para nuevas construcciones Docker, sin cambiar interfaz, esquema ni API. La referencia estable en `main` sigue siendo **app 1.1.1 / integración 1.2.1**; no cambia durante esta publicación. «Marca» sigue siendo solo presentación: se conservan claves `supermarket*`, IDs y valores, sin migración.

<img src="menu_compra/icon.png" alt="Icono de Menú y Compra" width="96" height="96">

Menú semanal, lista de la compra compartida y catálogo con precios por marca, en castellano. Los datos se guardan en tu Home Assistant OS, en una única base SQLite; sin cuentas propias de la app ni servicios de IA.

## Probar Telegram beta con tu app actual

Necesitas **Core 2026.11.1 o posterior** y tu app normal **1.1.1** funcionando. No cambies Core al canal beta. Para Telegram no necesitas cambiar de app; para probar además el empaquetado nuevo, usa la app Beta opcional descrita abajo.

1. Haz copia de seguridad de Supervisor/HA y exporta un JSON de la app. Conserva ID de entrada y opciones Telegram; no borres datos, claves ni entradas.
2. Añade `https://github.com/JLInF97/menu-compra-ha` a **Ajustes → Marketplace → Añadir desde enlace**, tipo **Integración**. En HACS ya instalado utiliza su opción equivalente para mostrar prereleases.
3. En **Dispositivos y servicios → Marketplace → dispositivo del repositorio Menú y Compra**, **habilita primero la entidad Pre-release**, deshabilitada por defecto, y **después enciende su interruptor**. Selecciona expresamente **1.3.0b3** / `v1.3.0b3` si está disponible en la release.
4. Instala la integración y **reinicia Home Assistant Core**, no solo la app. Si conservas tu app actual, mantiene **1.1.1**, identidad, `/data`, base, clave y entrada. Un único dominio atiende todas las entradas, incluidas las Beta.
5. Comprueba `/compra` y `/comprar leche, 2 pan, 1,4 manzanas` en tu Telegram existente. Para configurarlo por primera vez: **Menú y Compra → Configurar → Telegram**, selecciona su entidad de eventos y chats permitidos. Campos vacíos lo desactivan.

`/compra` presenta cantidades compactas: **1ud** → nombre sin prefijo, **2ud** → `2x nombre`, **1.4kg** → `1,4kg x nombre`. Conserva marcar/desmarcar y quitar con confirmación; muestra los IDs de fila como `#n` tanto en la lista como en `Marcar #n`/`Desmarcar #n`; `Quitar` queda sin número. No muestra ordinales visibles de posición, contadores ni botones ±1. Si crece, se reparte automáticamente respetando el máximo de texto de Telegram (**4096 caracteres**) y el presupuesto conservador de la implementación (**100 botones por mensaje**), sin paginación manual. El tercer Marcar actúa sobre la tercera fila del snapshot, no sobre una posición recalculada. Los lotes `/comprar` validan toda la sintaxis antes de escribir (máximo **20 productos**) y después procesan cada producto por separado: puede haber éxitos y errores parciales; **no son atómicos**. Se conservan TTL de 10 minutos, un solo uso, actor/chat/bot/tema, deduplicación y confirmaciones. Consulta [BETA.md](BETA.md) y [Telegram](HA_TELEGRAM.md).

Para volver, apaga Pre-release, **selecciona e instala explícitamente la última integración estable** (referencia actual: **1.2.1**) y reinicia Core. Apagar el interruptor no realiza un downgrade. No hay rollback automático de datos: las compras realizadas permanecen en la misma app.

### App Beta opcional: producción reconstruible

Para probar **app Beta 1.1.2b2**, añade `https://github.com/JLInF97/menu-compra-ha#beta` en la **tienda de aplicaciones de Supervisor**, no en Marketplace. Comprueba nombre y panel **Beta**, versión **1.1.2b2** y etapa **experimental**. El canal conserva slug `menu_compra`, pero su origen Supervisor `04d23e60` es distinto del normal estable `1872afc9`: **otra identidad, `/data`, base y clave; no se comparten ni sincronizan**. No toques la app normal para probarla. Una Beta 1.1.1b1 ya instalada desde ese mismo origen se actualiza en su propia ficha sin desinstalar y conserva sus datos.

Antes de copiar datos, exporta ambos destinos y pausa Telegram: importar una **COPIA del JSON REEMPLAZA el destino, no fusiona**. Una entrada nueva no hereda autorización; nunca asignes el mismo bot/chat activo a dos instalaciones. [Pasos y seguridad](BETA.md#app-beta-opcional-112b2).

El arreglo fija **OpenTelemetry API 1.45.2** y usa un **lock completo de producción con hashes** para evitar la incompatibilidad de arranque con 1.46.0 y FastAPI 0.162.5. Solo cambia empaquetado/dependencias y versión, metadatos, pie y caché; no la UI funcional, SQLite 4, JSON 3 ni bridge v1. El instalador ZIP es alternativa manual, no el método preferido frente al canal Supervisor.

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

**¿Vienes de la antigua app Beta 1.1.1b1 / integración 1.2.1b1?** La rama Supervisor `beta` ya está en **app 1.1.2b2** y no cambia en esta revisión; los tags, releases y assets históricos no se reescriben. Actualizar la misma app Beta conserva su origen y datos, no la convierte en estable. La integración **1.3.0b3** es compatible con ambas apps Beta y la normal 1.1.1. Si quieres salir del canal, sigue el [paso seguro a estable](INSTALACION.md#pasar-de-la-app-beta-a-estable). No hay fusión, sincronización ni rollback automático de datos. [Guía histórica archivada](https://github.com/JLInF97/menu-compra-ha/blob/v1.2.1b1/BETA.md).

## Uso y documentación

- Planifica varios platos por comida/cena y añade productos a la compra sin preparar recetas.
- Compra por nombre: una coincidencia se selecciona, varias requieren elegir y un producto nuevo se crea al confirmar. Catálogo, precios y lista permanecen sincronizados.
- Comparte menú y compra entre usuarios de HA, exporta JSON y conserva copias de seguridad. Todos los usuarios con acceso modifican los mismos datos; no hay listas privadas ni permisos propios.

| Guía | Contenido |
| --- | --- |
| [INSTALACION.md](INSTALACION.md) | Instalación nueva, adopción por Marketplace, actualizaciones, paso desde Beta, migración local/repositorio, ZIP y recuperación. |
| [BETA.md](BETA.md) | Telegram beta, app Beta opcional con arreglo de producción, opt-in y regreso a estable; historia archivada. |
| [PUBLICAR.md](PUBLICAR.md) | CLI pública del propietario: preparar y publicar la promoción estable tras probar la beta. |
| [Guía de uso y copias](menu_compra/DOCS.md) | Funciones de la interfaz, datos compartidos, persistencia y restauración. |
| [Home Assistant y Telegram](HA_TELEGRAM.md) | Telegram nativo, chats, comandos, acciones y seguridad; anexo histórico del blueprint. |
| [Enlace automático](ENLACE_AUTOMATICO.md) | Descubrimiento, estados y configuración manual avanzada. |
| [PRUEBAS.md](PRUEBAS.md) · [VERIFICACION.md](VERIFICACION.md) | Procedimientos reproducibles y evidencias con sus límites. |
| [Cambios de la app](menu_compra/CHANGELOG.md) · [Cambios de la integración](custom_components/menu_compra/CHANGELOG.md) · [Releases](https://github.com/JLInF97/menu-compra-ha/releases) | Historial y paquetes disponibles. |

Las versiones de app e integración son independientes. Consulta la disponibilidad y notas concretas en Releases; esta guía no certifica publicación ni CI nueva. La prerelease **v1.3.0b3** mantiene latest estable y `main` intactos; incluye integración **1.3.0b3**, fuentes y **`SHA256SUMS`**. El instalador app **`menu-compra-ha-1.1.2b2-instalar.zip`** permanece en la [entrega anterior v1.3.0b2](https://github.com/JLInF97/menu-compra-ha/releases/tag/v1.3.0b2), sin duplicarlo ni modificarlo. La futura promoción será **app estable 1.1.2 / integración 1.3.0**, no una versión ya publicada: el propietario debe indicar explícitamente ambas versiones en la [CLI pública](PUBLICAR.md). Consulta [GitHub Actions](https://github.com/JLInF97/menu-compra-ha/actions) y [VERIFICACION.md](VERIFICACION.md): las fixtures y la CI no sustituyen Core/Supervisor/Telegram reales ni hardware aarch64 físico.

[Repositorio](https://github.com/JLInF97/menu-compra-ha) · [Licencia MIT](LICENSE), copyright Jesús.

</details>
