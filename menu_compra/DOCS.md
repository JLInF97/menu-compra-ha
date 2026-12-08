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

# Guía de uso de Menú y Compra

**BETA opt-in: app 1.1.2b2 · integración HA 1.3.0b2.** Esta app corrige el HTTP 500 causado por FastAPI 0.162.5 y OpenTelemetry 1.46.0: producción instala `requirements.lock` completo con hashes y OpenTelemetry 1.45.2. No cambia la interfaz gráfica, la marca, los datos, la API ni los esquemas (SQLite 4, JSON 3, bridge v1). «Supermercado» pasa a «Marca» solo en la presentación: sin migración, conserva claves `supermarket*`, IDs y valores. Las entradas separadas por origen mantienen el comportamiento probado en beta. Para instalar, actualizar, adoptar Marketplace o cambiar de origen, consulta **[INSTALACION.md](https://github.com/JLInF97/menu-compra-ha/blob/beta/INSTALACION.md)**.

El canal Supervisor es `https://github.com/JLInF97/menu-compra-ha#beta`, con nombre **Menú y Compra (beta)** y stage experimental. La estable sigue en app 1.1.1/integración 1.2.1: esta entrega no la publica ni modifica. La integración beta admite también las apps 1.1.0, 1.1.1b1 y 1.1.1. La app Beta no cambia de identidad ni comparte datos con la normal. [Paso seguro desde Beta](https://github.com/JLInF97/menu-compra-ha/blob/beta/INSTALACION.md#pasar-de-la-app-beta-a-estable) · [Historia beta](https://github.com/JLInF97/menu-compra-ha/blob/beta/BETA.md). No hay fusión, sincronización ni rollback automático de datos.

## Requisitos

- **Home Assistant OS**, Supervisor y arquitectura **amd64** o **aarch64**. Home Assistant Container por sí solo no instala estas apps; no se declara soporte de 32 bits.
- Administrador para instalar/reiniciar y acceso a Internet para descargar imagen/dependencias. Samba o Terminal & SSH solo se necesitan si eliges la copia manual de archivos.
- Para la integración y Telegram nativo: **Home Assistant Core 2026.11.1 o posterior**. Las versiones son independientes: app 1.1.2b2 e integración 1.3.0b2.

[Repositorio público](https://github.com/JLInF97/menu-compra-ha) · [Releases](https://github.com/JLInF97/menu-compra-ha/releases) · [Licencia MIT](https://github.com/JLInF97/menu-compra-ha/blob/beta/LICENSE) · [Comprobaciones y límites](#comprobaciones-y-límites).

## Instalar la app y, opcionalmente, la integración

1. **App Beta 1.1.2b2:** añade `https://github.com/JLInF97/menu-compra-ha#beta` en **Ajustes → Aplicaciones → Instalar aplicación → ⋮ → Repositorios**. Instala, inicia, revisa Registro y activa Mostrar en la barra lateral; abre Interfaz web por Ingress. No publiques el puerto 8099.
2. **Integración 1.3.0b2:** en **Ajustes → Marketplace → Añadir desde enlace** (*Add from link*), añade `https://github.com/JLInF97/menu-compra-ha` (sin `#beta`) como repositorio personalizado, tipo **Integración**, activa **Pre-release** y selecciona expresamente **1.3.0b2**. Activar el interruptor no instala una versión por sí solo. **Reinicia Core**, no solo la app. Es el sucesor integrado de HACS, no se instala el HACS antiguo en Core 2026.11 ni se afirma inclusión/aprobación en el catálogo global.
3. Comprueba **Menú y Compra** en **Ajustes → Dispositivos y servicios**: bajo Supervisor el enlace es automático, sin escribir URL ni copiar claves. Con varias instalaciones, elige la correcta.
4. Telegram es opcional: abre **Menú y Compra → Configurar → Telegram**, selecciona la entidad de eventos de tu bot HA existente y autoriza explícitamente los IDs de chats. Al guardar se activa la escucha nativa; vaciar los campos la desactiva. **No necesita ZIP, blueprint ni automatización.** Marketplace instala solo `custom_components/menu_compra`, no la app.

El instalador local de la app es `menu-compra-ha-1.1.2b2-instalar.zip`; la alternativa manual de integración es `menu-compra-ha-1.3.0b2-integracion.zip`. No los intercambies: la app local va completa en `/local_apps/menu_compra/` o la antigua `/addons/menu_compra/`, nunca ambas; el componente va en `/config/custom_components/menu_compra/`. `Dockerfile` y `config.yaml` deben estar juntos. [Pasos completos y diagnóstico de instalación](https://github.com/JLInF97/menu-compra-ha/blob/beta/INSTALACION.md#alternativa-manual-con-zip).

**Datos existentes:** copia Supervisor + exportación JSON → integración beta 1.3.0b2 → reinicio de Core → actualizar la MISMA app Beta a 1.1.2b2, sin desinstalar ni cambiar slug, claves o ID. Desde estable, la app `#beta` es otra instalación: no actualiza la estable ni comparte su `/data`. Para probar copia JSON a Beta solo tras guardar una copia de ambas instalaciones y pausar Telegram. Para adoptar una copia manual, no borres carpeta, entrada, `.storage`, base ni automatizaciones. Local y repositorio son instalaciones con otro `/data`, no una actualización en el mismo sitio.

**Desde app Beta:** exporta Beta si quieres conservar cambios, copia también la estable y pausa Telegram de ambas entradas y las acciones en curso. Primero integración estable 1.2.1 y reinicio; después actualiza/instala app normal 1.1.1 desde la URL sin `#beta`. Si trasladas datos, restaura en estable una **COPIA del JSON del origen elegido: REEMPLAZA el destino, no mezcla**, sobrescribiendo sus datos actuales. Si ambas bases cambiaron hay que decidir qué datos conservar. Verifica primero datos y entrada; detén Beta, deshabilita autoarranque y **solo su entrada** antes de reactivar Telegram estable. Nunca la misma entidad/chats activos en ambas entradas; la deduplicación no evita dos escritores.

## Primeros pasos

### Catálogo y marcas

El campo antes llamado «Supermercado» se presenta ahora como **Marca**. Es solo un cambio de nombre: los registros existentes, su funcionamiento y sus relaciones se conservan. Por compatibilidad, la API y las copias JSON mantienen las claves `supermarkets`, `supermarket_id` y `supermarket_name`; no es necesario migrar ni volver a introducir datos.

1. Crea tus marcas y ajusta las categorías a tu forma de comprar.
2. Da de alta productos con nombre, categoría, marca y unidad (`ud`, `kg` o `l`). Elige una unidad coherente con el precio: por pieza, por kilogramo o por litro.
3. Introduce tus precios reales en euros. Internamente se guardan como enteros de céntimos para evitar errores de coma flotante en los importes.
4. Para comparar marcas, crea registros del producto para cada una. No se consultan folletos, tiendas en línea ni bases de precios externas.

El catálogo empieza sin productos ni precios de ejemplo. Incluye categorías iniciales y la marca **Sin especificar**. Ya no existe la opción Archivar. Los productos archivados en versiones antiguas se conservan y vuelven a estar visibles para que puedas editarlos o eliminarlos.

### Eliminar un producto definitivamente

La ficha ofrece **Eliminar producto**, con confirmación. Borra el producto del catálogo, sus líneas de compra, todo su historial de precios y sus asociaciones de ingredientes antiguas. No crea una papelera ni una marca de archivo. No borra textos libres del menú, aunque contengan el mismo nombre.

El borrado actúa sobre la base actual. No puede reescribir copias JSON, copias de Home Assistant ni archivos descargados previamente. SQLite usa `secure_delete` para reducir restos internos; no se promete borrado forense del disco o de copias externas.

### Enlace automático con Home Assistant y Telegram

Instala/inicia la **app Beta 1.1.2b2**, instala la **integración beta 1.3.0b2** desde **Ajustes → Marketplace** y **reinicia Core**. Con una sola app descubierta la entrada se crea automáticamente en **Ajustes → Dispositivos y servicios**, sin escribir URL ni copiar claves. Con varias instalaciones hay que elegir, nunca se selecciona una arbitrariamente. La app no instala código en `/config` por sí sola; Marketplace gestiona el componente. La alternativa manual es `menu-compra-ha-1.3.0b2-integracion.zip`.

**Telegram nativo, sin ZIP ni blueprint:** en **Menú y Compra → Configurar → Telegram**, elige la entidad de eventos de Telegram Bot y los IDs de chats permitidos. Al guardar se activa la escucha; una lista vacía o quitar la entidad la desactiva. **El descubrimiento no autoriza chats ni grupos** y Telegram Bot también debe permitir esos chats. Reutiliza el bot existente; no añadas otro bot, polling ni webhook. Autorizar un grupo permite iniciar comandos a todos sus miembros, no es una lista de usuarios individuales. Los botones siguen ligados al actor/chat/bot/tema.

Al actualizar desde 1.1.x se conservan entidad y chats autorizados; la escucha comienza tras reiniciar Core sin nueva autorización del bot. Recomendamos desactivar **solo la antigua automatización Telegram de Menú y Compra**, nunca las demás del bot. No se borra ni modifica automáticamente ninguna automatización. El blueprint de ruta Git estable y `menu_compra.telegram_update` quedan solo como compatibilidad histórica, con router, nonces y deduplicación compartidos para evitar doble escritura/respuesta dentro de sus límites volátiles. [Guía Telegram, comandos y acciones](https://github.com/JLInF97/menu-compra-ha/blob/beta/HA_TELEGRAM.md) · [Guía del enlace automático](https://github.com/JLInF97/menu-compra-ha/blob/beta/ENLACE_AUTOMATICO.md).

Una app nueva bajo Supervisor activa la conexión y genera una clave al arrancar; los ajustes existentes conservan clave y estado. Si estaba desactivada (`enabled: false`), pulsa **Activar** solo si quieres usarla; no hay campos que rellenar. Supervisor proporciona la identidad real de la app, no se adivina un hostname ni un prefijo de repositorio. La API de máquina sigue limitada a menú, compra y consultas de catálogo con Bearer propio; no cambia las protecciones web ni habilita puertos. Docker sin Supervisor, desarrollo y migraciones especiales disponen de **Configuración manual avanzada**, no es el flujo normal.

Desactivar impide nuevas llamadas, conserva la clave y retira el anuncio; el reinicio no reactiva una desactivación explícita. Regenerar invalida la clave anterior y reanuncia: la entrada gestionada de la misma app la actualiza automáticamente; solo el modo manual requiere copiarla. La clave se guarda en `/data/ha_bridge.json`, excluido de exportaciones JSON e instaladores, pero incluido en una copia completa de Supervisor: protege tus copias. Restaurar un JSON de datos no cambia la conexión. Autorizar un grupo permite gestionar los datos compartidos a sus participantes según las reglas de los botones.

En Datos y ajustes, `announced` solo indica **anuncio aceptado por Supervisor**, no prueba que Core haya terminado de enlazar. Si Core está apagado o falta el componente, hay reintentos por intervalo sin bloquear la interfaz ni rotar la clave; instala/actualiza el componente, reinicia Core y comprueba la entrada y una acción de lectura. `unavailable` no se soluciona inventando una URL: consulta [estados y diagnóstico](https://github.com/JLInF97/menu-compra-ha/blob/beta/ENLACE_AUTOMATICO.md#estados-y-diagnóstico).

La interfaz web y las funciones locales siguen disponibles sin Telegram. Telegram necesita Internet y recibe el contenido de los mensajes que envíes o consultes. Las pruebas locales no equivalen a verificar una instalación real en Core/Supervisor.

### Gestionar categorías y marcas

En **Datos y ajustes** están los gestores para crear, editar y eliminar categorías y marcas. Las categorías permiten nombre, orden y marca de congelados. Los cambios se reflejan en el catálogo y en la lista.

Las listas de gestión no muestran «Sin especificar». Esa opción sigue existiendo y se puede seleccionar al editar un producto, sin perder sus asignaciones ni el contador de pendientes.

Eliminar una categoría o marca ordinaria reasigna sus productos a **Sin especificar**, sin borrarlos ni borrar precios; el historial conserva el nombre de una marca eliminada y la señala como eliminada. La categoría y marca **Sin especificar no se pueden editar ni borrar nunca**, aunque estén vacías. «Sin categoría», de versiones anteriores, se convierte automáticamente a la nueva categoría protegida, preservando los productos. Si mover los productos de una marca provocaría dos registros con el mismo nombre en la marca genérica, se rechaza la operación completa: reasigna o distingue esos productos antes de intentarlo de nuevo.

### Menú semanal con varios platos

El menú tiene siete días, con comida y cena. En cada franja puedes guardar varios platos independientes: por ejemplo, **Filetes de cerdo** y **Patatas** en la comida; **Arroz** y **Pollo** en la cena. Usa **Añadir plato** y **Otro plato** para escribir cada uno en su propio campo. Cada plato se edita o elimina por separado, sin sobrescribir los demás. Se admiten hasta 20 platos por comida o cena.

No se divide automáticamente una frase por la palabra «y»: «arroz y leche» podría ser el nombre completo de un plato. Si quieres dos entradas, usa dos campos. La vista semanal ya no muestra subtítulo ni recuentos de platos/comidas y utiliza nombres más grandes.
Un toque en una franja vacía abre el alta de un plato; un toque en el nombre de un plato abre su edición. Se mantienen los accesos por teclado y los botones existentes.

### Añadir a la compra sin recetas

Abre la edición de un plato o crea uno nuevo y pulsa el enlace subrayado **Añadir a la compra** que está justo bajo su nombre. No aparece de forma permanente en las tarjetas semanales. Esa acción añade a la compra sin guardar ni cerrar el editor de menú; guarda el menú al terminar.

- Una coincidencia se autoselecciona, aunque sea parcial. Se usa su precio y **cantidad 1 en su unidad de venta**, salvo que la ajustes; si se vende por kg, 1 equivale a 1 kg.
- Si hay varias candidatas, incluidas dos, eliges producto y marca. No se decide una marca al azar.
- Si no hay coincidencias, al confirmar se crea el producto automáticamente con **precio 0 €, unidad ud, categoría Sin especificar y marca Sin especificar**. No se pide otro formulario. Después puedes completar su ficha en Productos.

La comparación exacta no distingue mayúsculas/minúsculas, incluidas las letras acentuadas, pero sí respeta las tildes y el nombre completo. Una coincidencia exacta tiene prioridad sobre nombres parecidos.

No necesitas recetas, ingredientes ni asociaciones previas. Las antiguas recetas de 0.1.0 se conservan en la base de datos y las copias por compatibilidad; no se muestran ni se exigen en el flujo nuevo. Si uno de esos ingredientes antiguos impide cambiar una unidad, crea otro producto para no reinterpretar sus cantidades guardadas.

### Duplicar a la semana siguiente

En la navegación semanal está el botón **Duplicar a la semana siguiente**. La confirmación indica la semana destino. Se desplazan los platos siete días manteniendo comida/cena y su orden; no se modifica la lista de la compra.

Se conservan los platos existentes de destino y se omiten los que ya estén presentes por día, comida/cena y nombre. Pulsarlo otra vez no duplica lo ya copiado. Si una comida de destino superaría los 20 platos, se rechaza toda la operación sin copiar una parte ni borrar nada.

### Lista de la compra y precios

El nombre del producto y el botón Editar de cada línea abren directamente su ficha. Los nombres son más grandes y los controles de unidades más compactos. En Productos, «+ A la lista» agrega directamente 1 unidad del producto de esa tarjeta al precio actual, sin pedir cantidad ni precio; puedes ajustarlos después.

El editor abierto desde la compra no incluye campo de notas; las notas antiguas se conservan sin cambiarlas al guardar. En el catálogo se mantiene su edición habitual.

El badge de Productos indica cuántos registros tienen categoría **Sin especificar**, no cuántos tienen marca genérica. Se oculta cuando todos están clasificados y cambia al crear, editar o eliminar productos.

- Escribe el nombre en **Añadir a la lista** y confirma: una coincidencia se autoselecciona, varias requieren elegir y un nombre inexistente se crea a precio 0 con valores genéricos. No se crea nada mientras escribes, solo al confirmar.
- Los botones **−/+** restan o suman 1 de la unidad del producto; el campo sigue admitiendo edición manual y fracciones. Restar nunca elimina la línea: al llegar a 1 o menos se deshabilita −. Para quitarla utiliza Quitar.
- Puedes indicar un precio al añadirlo; si cambia el del catálogo se registra en su historial.
- La lista se agrupa por categorías y deja siempre **congelados al final**.
- La pantalla muestra título, contador comprados/total y lista, sin panel de pendientes ni notas. En móvil, el alta está en el **+ flotante**, por encima de la navegación fija inferior. En escritorio permanece Añadir a la lista.
- Para exportar, **Limpiar comprados** o **Limpiar todos** utiliza Datos y ajustes. Limpiar todos pide confirmación y solo vacía la lista: no elimina catálogo, historial o menú.
- Añadir otra vez un producto pendiente suma la cantidad y aplica el precio actual a esa línea. Si ya estaba comprado, vuelve a quedar pendiente con la nueva cantidad.

La lista está **sincronizada con el catálogo**. Editar el producto o su precio actualiza precio, marca, categoría y unidad de su línea, conservando cantidad y marca de comprado. Se aplica también a líneas antiguas al arrancar o restaurar. El historial de precios se conserva por separado; no es un historial de tickets ni de compras cerradas.

## Compartir en casa y privacidad

### Altura visible dentro de Home Assistant

La barra móvil, el FAB y los diálogos se ajustan al viewport visible y, cuando comparten origen, a la posición y recortes del iframe y sus contenedores, incluidos hosts Shadow DOM. No se resta una altura fija de banner ni se modifica la página de Home Assistant. Se recalcula al redimensionar, rotar o cambiar el banner.

Si se incrusta en una página de otro origen, el navegador impide leer su geometría externa y se usa el viewport propio como alternativa. Las comprobaciones del banner se realizan en un simulador local; no sustituyen la verificación en el dispositivo real.

Cada persona entra con su propia cuenta de Home Assistant. Ingress gestiona el inicio de sesión; la app no pide otra contraseña. `panel_admin: false` permite mostrar el panel a usuarios no administradores.

Todos los que acceden a esta app trabajan sobre **los mismos datos**: catálogo, lista, menú e historiales. No hay separación por usuario, acceso de solo lectura ni papelera de restauraciones. También pueden reemplazar los datos con una restauración JSON. Concede acceso solo a personas de confianza y recarga la vista para recoger cambios hechos desde otro dispositivo.

Los datos se almacenan localmente y no se envían a servicios de IA. Un JSON exportado contiene información doméstica: guárdalo en un lugar privado.

## Persistencia, copias y restauración

### Copias de Home Assistant

La base de datos está en **`/data/menu_compra.sqlite3`**, en el almacenamiento privado y persistente que proporciona el Supervisor. Se conserva al reiniciar y actualizar la app. No necesitas mapear `/share`, `/config` ni el directorio de Home Assistant.

Crea una copia de seguridad de Home Assistant que **incluya Menú y Compra** antes de actualizar o de modificar muchos datos. La configuración usa **`backup: cold`**: el Supervisor detiene temporalmente la app para copiar SQLite de forma coherente. Mientras se hace la copia, no estará disponible. Para recuperar esa copia, utiliza la restauración de Home Assistant e incluye los datos de esta aplicación.

No copies el archivo SQLite mientras esté en uso: puede haber datos en los archivos auxiliares WAL. Prefiere las copias del Supervisor o la exportación JSON. Antes de desinstalar, exporta el JSON y crea una copia: la desinstalación puede eliminar el almacenamiento de la app.

### Exportación JSON de la aplicación

La API ofrece **`GET api/backup`**, relativo a la raíz de la app. Devuelve un documento con `format: "menu-compra"`, `version: 3`, fecha de exportación y las tablas de categorías, marcas, productos, historial de precios, datos antiguos de recetas/ingredientes, menú y lista. No es la exportación de la compra en texto. El restaurador admite **versiones 1, 2 y 3**; las copias antiguas se convierten sin perder sus platos.

La copia JSON admite hasta **64 MiB y 100.000 registros** sumando todas las tablas. Si los supera, la exportación se rechaza con una explicación en lugar de descargar un archivo imposible de restaurar: utiliza una copia de seguridad de Home Assistant que incluya la aplicación. Las copias que exporta la app dentro de esos límites son compatibles con su restaurador.

Si utilizas las acciones de copia de la interfaz, guarda el archivo descargado fuera de Home Assistant. El mecanismo por API también se puede usar desde la consola del navegador, **seleccionando el contexto del iframe de Menú y Compra**, no el de la página principal de Home Assistant:

```javascript
{
  const response = await fetch('api/backup');
  if (!response.ok) throw new Error(await response.text());
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement('a');
  link.href = url;
  link.download = 'menu-compra-copia.json';
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
```

Las rutas de documentación `/api/backup` y `/api/restore` son internas al servidor. En Ingress usa **`api/backup`** y **`api/restore`** sin la barra inicial; la URL de Home Assistant incorpora un prefijo variable. No publiques ni compartas el token de esa URL.

### Restauración JSON: reemplaza todos los datos

**Exporta primero el estado actual.** La restauración no mezcla ni añade: reemplaza el contenido compartido de la aplicación. Avisa a los demás usuarios para que dejen de editar durante la operación.

Antes de restaurar, guarda aparte la entidad y los IDs de chats de **Menú y Compra → Configurar → Telegram** (son opciones, no secretos). Vacía esos campos y guarda para desactivar la escucha nativa; espera a que termine cualquier acción en curso. Si conservas una automatización legacy de Menú y Compra, mantenla desactivada también, sin tocar otras automatizaciones del bot. Evita escrituras concurrentes desde UI, Telegram o acciones HA. Las comprobaciones de identidad de botones se comparan antes de escribir, pero no son una precondición atómica del backend: no sustituyen esta pausa.

Envía el JSON completo obtenido anteriormente mediante **`POST api/restore`**, con `Content-Type: application/json` y **`X-Menu-Compra: 1`**. La app valida el formato y las relaciones y lo restaura de forma transaccional. No edites a mano las tablas ni importes una lista de compra en texto como si fuera una copia.

Si necesitas restaurar por API desde el navegador, abre el contexto de consola del iframe de esta app y ejecuta este selector de archivo. La confirmación es obligatoria porque la operación es destructiva:

```javascript
{
  const file = await new Promise(resolve => {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = '.json,application/json';
    input.onchange = () => resolve(input.files[0] || null);
    input.oncancel = () => resolve(null);
    input.click();
  });
  if (file) {
    const data = JSON.parse(await file.text());
    if (confirm('Se reemplazarán TODOS los datos compartidos. ¿Continuar?')) {
      const response = await fetch('api/restore', {
        method: 'POST',
        headers: {'Content-Type': 'application/json', 'X-Menu-Compra': '1'},
        body: JSON.stringify(data)
      });
      if (!response.ok) throw new Error(await response.text());
      location.reload();
    }
  }
}
```

Después, comprueba el catálogo, la lista y el menú. Solo entonces vuelve a seleccionar entidad y chats en **Configurar → Telegram** para reactivar la escucha y abre un panel nuevo con `/menuc`. El JSON no contiene esas opciones ni los secretos de conexión; conserva su configuración aparte o una copia completa de HA protegida. Conserva también una copia del código fuente de la app: una exportación JSON contiene los datos, no el instalador ni la imagen.

## Actualizar una instalación local

La [guía de actualización](https://github.com/JLInF97/menu-compra-ha/blob/beta/INSTALACION.md#actualizar) detalla copias, adopción de una integración manual mediante Marketplace y orden de despliegue. Resumen:

1. Exporta JSON y crea una copia HA que incluya app y configuración de la integración.
2. Para probar esta beta, activa **Pre-release**, selecciona expresamente **integración 1.3.0b2** y **reinicia Core**; después sustituye los archivos de la misma app local de pruebas por la **app 1.1.2b2 completa**, en `/local_apps/menu_compra/` o la antigua `/addons/menu_compra/`. Busca actualizaciones y pulsa Actualizar. No cambies el slug ni `/data`.
3. No uses la app Beta como actualización de la app estable del repositorio. Local, repositorio normal y repositorio `#beta` tienen identidades y datos separados. Conserva la estable; no actives la misma entidad/chats en ambas entradas.
4. Comprueba Registro, versión, datos por Ingress y una acción de lectura. Recarga el navegador si conserva recursos anteriores.

No desinstales, no recrees la entrada ni la automatización y no regeneres claves. Si pasas desde Telegram 1.1.x, desactiva solo su antigua automatización de Menú y Compra: ya no es necesaria. No toques las demás automatizaciones del bot. Al adoptar Marketplace no borres primero la carpeta del componente ni `.storage`. Para la misma app se conservan ID de entrada, entidad Telegram y chats/opciones; una entrada manual con el mismo origen puede adoptarse, pero otra instalación exige resolver el conflicto. Se respeta `enabled: false`: pulsa Activar solo si quieres enlazar. La integración admite backends anteriores durante la transición y las apps 1.1.0, 1.1.1b1 y 1.1.1, además de 1.1.2b2 y su futura promoción 1.1.2. No se prometen reajustes automáticos de datos.

Para cambios propios, incrementa la versión de la app antes de buscar actualizaciones; si no es superior a la instalada, no aparecerá una actualización local nueva. Pasar de app local a app del repositorio no es este procedimiento: requiere [migración de datos y selección explícita](https://github.com/JLInF97/menu-compra-ha/blob/beta/INSTALACION.md#migrar-de-app-local-a-app-del-repositorio), porque tienen almacenamientos separados.

## Seguridad y detalles del empaquetado

- Imagen base multi-arquitectura **`python:3.12-slim`**, con `FROM` directo. No se necesita `build.yaml`, actualmente obsoleto.
- Se utiliza `init: true`: esta imagen no contiene S6 ni Bashio y el Supervisor añade el init de Docker.
- Uvicorn escucha en `0.0.0.0:8099` **dentro** del contenedor. No hay `ports`, `host_network` ni permisos ampliados `hassio_api`/`homeassistant_api`. El descubrimiento solo usa las rutas de Supervisor autorizadas para la propia app; no instala archivos en `/config`.
- Ingress llega desde **`172.30.32.2`**; el backend limita el acceso a ese origen en producción. La comprobación local de salud tiene una excepción específica para localhost.
- `run.sh` usa `exec` y **`--no-proxy-headers`**: la comprobación debe ver la IP real de la conexión, no `X-Forwarded-For`.
- `MENU_COMPRA_DATA_DIR=/data` en producción. **`MENU_COMPRA_DEV=1` solo en desarrollo**, con escucha local en `127.0.0.1`: desactiva la restricción de Ingress y no añade autenticación.
- Las mutaciones de la API requieren `X-Menu-Compra: 1` como protección CSRF. La interfaz lo envía.
- Dependencias fijadas en `requirements.txt` y cierre transitivo completo con hashes en `requirements.lock`. Docker instala con `pip --require-hashes -r requirements.lock`, sin resolver transitivas nuevas. OpenTelemetry API 1.45.2 está fijado por compatibilidad con FastAPI 0.162.5; 1.46.0 cambia la firma del logger y causa HTTP 500.
- Regenerar desde la raíz con `uv pip compile menu_compra/requirements.txt --generate-hashes --python-version 3.12 --universal --output-file menu_compra/requirements.lock`. Verificar ruedas binarias Linux amd64/aarch64 y el smoke Docker antes de publicar; el lock no sustituye esas pruebas.

## Resolución de problemas

| Síntoma | Qué revisar |
| --- | --- |
| No aparece entre las apps locales | Ruta local correcta, sin doble carpeta; `config.yaml` en la raíz; arquitectura compatible. Buscar actualizaciones y recargar con Ctrl+F5. Consultar los registros del **Supervisor**, no solo los de la app. |
| Falla la construcción | Acceso a Docker Hub y PyPI, espacio disponible y detalles del registro del Supervisor. No hacen falta `BUILD_FROM`, `build.yaml`, Bashio ni S6. |
| `dockerfile is missing` | Usa el ZIP 0.2.0 o posterior. Confirma que `Dockerfile`, sin extensión `.txt`, esté junto a `config.yaml` dentro de la carpeta local de la app. El ZIP 0.1.0 lo omitía por error. |
| `run.sh` no se encuentra o no arranca | El archivo debe tener finales LF y estar incluido. El Dockerfile le da permisos ejecutables. |
| 403 al entrar directamente por IP/puerto | Es la restricción esperada en producción. Entra desde Home Assistant/Ingress; no actives modo de desarrollo para saltártela. |
| La página carga sin recursos o la API falla | Recarga; los enlaces deben ser relativos a Ingress. No uses `/api/...` ni `/static/...` desde su interfaz. |
| Una petición manual de escritura falla | Usa JSON y la cabecera `X-Menu-Compra: 1`, desde el contexto Ingress correcto. No se necesita un token de administrador de Home Assistant. |
| Un usuario no ve el panel | Comprueba que se activó Mostrar en la barra lateral y que tiene acceso a la app; `panel_admin` está a `false`. |
| Precio o marca desactualizado | Comprueba que tienes 1.1.2b2 en Beta y recarga la interfaz. Al editar la ficha, la lista se sincroniza; una sesión abierta en otro dispositivo puede necesitar recarga. |
| No aparece la entrada automática | App Beta 1.1.2b2/integración 1.3.0b2, reinicio de Core y conexión activada. `announced` solo confirma el anuncio a Supervisor. Revisa Dispositivos y servicios; consulta la guía de enlace, sin publicar secretos. |
| Servidor no disponible o enlace pendiente | Arranca app/Core, instala el componente si falta y reinicia Core. Hay reintentos sin rotar claves; no abras puertos ni actives modo DEV para arreglarlo. |
| Se descubren varias apps | Elige explícitamente la correcta; local y repositorio tienen datos separados y no se migra la entrada en silencio. |
| Un plato no coincide con un producto | Usa Añadir a la compra: permite escoger entre coincidencias o crear el producto. No se buscan ingredientes de recetas ni se descompone el texto automáticamente. |
| Los datos parecen haberse perdido en desarrollo | Revisa `MENU_COMPRA_DATA_DIR`: otra carpeta implica otra base de datos. En HA el directorio debe ser `/data`. |

## Comprobaciones y límites

Las comprobaciones históricas del empaquetado y de la app anteriores a 1.1.0 se resumen a continuación; **no certifican el nuevo enlace automático**. Incluyen la ruta `local_apps`, el nombre antiguo, Ingress, `init` y las copias en frío:

- Manifiesto remoto de `python:3.12-slim` consultado: incluye Linux `amd64` y `arm64` (el equivalente de `aarch64` en Docker). No implica haber construido ni arrancado la imagen.
- YAML leído con un analizador y aserciones de identidad, arquitecturas, Ingress, `init: true`, copias en frío y ausencia de puertos/permisos adicionales.
- Sintaxis de `run.sh` con `sh -n`; finales LF, `exec` y argumento `--no-proxy-headers` verificados.
- FastAPI `0.162.5` y Uvicorn `0.54.0` consultados en PyPI. Resolución de dependencias solo con paquetes binarios para Python **3.11 y 3.12**, tanto Linux **amd64** como **aarch64**, sin conflictos. Esto no es ejecutar los paquetes en esos cuatro destinos.
- Arranque HTTP real con Python **3.11.16**, dependencias fijadas y SQLite temporal: salud 200, acceso directo 403 en modo producción y cabecera `X-Forwarded-For` incapaz de eludir la restricción. En modo desarrollo, lectura del catálogo y exportación JSON versionada correctas. No se utilizaron datos reales ni un servidor de Home Assistant.

**La confirmación del usuario en un Home Assistant de test corresponde a 1.0.0, no a 1.1.0; no incluyó hardware aarch64.** El agente no ejecutó esa instalación ni usó sus credenciales. Los documentos raíz [VERIFICACION.md](https://github.com/JLInF97/menu-compra-ha/blob/beta/VERIFICACION.md), [PREPUBLICACION.md](https://github.com/JLInF97/menu-compra-ha/blob/beta/PREPUBLICACION.md) y [CIERRE-1.0.0.md](https://github.com/JLInF97/menu-compra-ha/blob/beta/CIERRE-1.0.0.md) conservan ese contexto histórico.

La [CI de 1.1.0](https://github.com/JLInF97/menu-compra-ha/actions/runs/45472915668) es histórica: no constituye una CI nueva de la integración 1.2.1. Consulta disponibilidad de la release concreta y su CI; sus pruebas y ZIP requieren evidencias propias. Las fixtures Supervisor/Core, los helpers y esquemas aislados no son una prueba en un runtime real de Home Assistant. Esta guía no certifica una CI nueva ni el enlace con Core/Supervisor real o la entrega al bot real.

Al desplegar en otro dispositivo o arquitectura conviene repetir detección en la tienda, construcción/arranque, Ingress, persistencia tras reinicio/actualización y recuperación de copias. La comprobación aarch64 sigue pendiente. La automatización Docker arm64 bajo QEMU, una vez ejecutada, no sustituirá una prueba completa en HA sobre hardware aarch64.

## Referencias oficiales

- [Marketplace y repositorios personalizados](https://www.home-assistant.io/integrations/marketplace/).
- [Transición de HACS](https://www.hacs.xyz/docs/marketplace/).
- [Importación y actualización de blueprints](https://www.home-assistant.io/docs/automation/using_blueprints/) (solo para el anexo histórico de compatibilidad 1.1.x).
- [Primera app: carpeta local e instalación](https://contributors.home-assistant.io/apps/first-app/).
- [Referencia de config.yaml](https://contributors.home-assistant.io/apps/reference/configuration/).
- [Ingress: IP de origen, usuarios y rutas relativas](https://contributors.home-assistant.io/apps/guides/ingress/).
- [Imagen, init y Dockerfile sin build.yaml](https://contributors.home-assistant.io/apps/guides/dockerfile/).
- [Almacenamiento y entorno proporcionado por el Supervisor](https://contributors.home-assistant.io/apps/reference/environment/).
- [FastAPI en PyPI](https://pypi.org/project/fastapi/) y [Uvicorn en PyPI](https://pypi.org/project/uvicorn/).

</details>
