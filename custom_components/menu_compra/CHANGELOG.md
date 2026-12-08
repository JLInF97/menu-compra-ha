# Cambios de la integración Menú y Compra

## 1.3.0 · estable

- Promoción de `1.3.0b3`: mismo código funcional de integración; sólo versión, documentación y metadatos de publicación.
- Compatible con app 1.1.1, Beta 1.1.2b2 y nueva estable 1.1.2. Instalar integración y reiniciar Core antes de actualizar la app normal.
- La app Beta conserva rama e identidad separadas; no se fusionan datos.

## 1.3.0b3 · BETA: números en la compra de Telegram

- Recupera el ID de fila `#n` en la lista y en `Marcar #n` / `Desmarcar #n`; `Quitar` permanece sin número. Formato: `☐ #24 · 1,2kg x arroz · Sin especificar`.
- Conserva cantidades compactas, lista completa sin paginación manual, compra por lotes y callbacks opacos ligados al snapshot original. Sin cambios en la app, base de datos ni API.

## 1.3.0b2 · BETA opt-in

- Corrige el ensayo de promoción: pruebas de metadatos verifican tanto el canal beta como el estable, sin omitir seguridad ni CI.
- Misma funcionalidad Telegram; compatible con apps 1.1.2b1, 1.1.2b2 y 1.1.2. La CLI conserva todas las guías como historia y mantiene límites/seguridad en las instrucciones actuales.

## 1.3.0b1 · BETA Telegram y app Beta 1.1.2b1

- Compra Telegram compacta: 1ud → nombre sin prefijo, 2ud → `2x nombre`, 1.4kg → `1,4kg x nombre`; conserva marcar/desmarcar y quitar con confirmación, sin IDs públicos, contadores ni botones ±1. Sin paginación manual: división automática por texto (máximo Telegram 4096 caracteres, con margen UTF-16) y presupuesto conservador de implementación de 100 botones por mensaje. Si se agota el presupuesto global de tickets, se envía la lista completa en modo solo lectura, sin botones muertos ni filas omitidas.
- `/comprar leche, 2 pan, 1,4 manzanas`: hasta 20 productos, cantidades independientes y decimales con coma o punto. Sintaxis completa validada antes de escribir; después procesamiento por producto, elecciones de marca y errores parciales. Un fallo de backend detiene el resto e informa de añadidos, interrumpido y no intentados; no es un lote atómico y no revierte éxitos previos. Consultar la compra antes de repetir tras perder una respuesta.
- Los botones se corresponden en orden con las filas del snapshot, sin números visibles: el tercer Marcar actúa sobre su tercer producto. No se resuelven de nuevo por posición. Nonces opacos, TTL de 10 minutos, actor/chat/bot/tema, deduplicación, confirmaciones e identidad revalidada se conservan; no se añaden garantías de atomicidad.
- Telegram funciona con la app normal **1.1.1 ya instalada y funcionando, sin actualizarla**; también con Beta antigua 1.1.1b1 y Beta nueva **1.1.2b1**. La app Beta corrige únicamente empaquetado/dependencias de producción, versión, metadatos y pie/caché: **OpenTelemetry API 1.45.2** y **lock completo de producción con hashes** evitan la incompatibilidad de arranque de FastAPI 0.162.5 con 1.46.0 en construcciones Docker nuevas. Sin cambios de UI funcional, esquema ni API: SQLite 4, JSON 3, bridge v1 y claves `supermarket*` intactos.
- Opt-in Marketplace/HACS: habilitar primero la entidad Pre-release, después encender el interruptor, instalar **1.3.0b1** y reiniciar Core. Un único dominio atiende todas las entradas. Para volver, instalar explícitamente la última estable y reiniciar; apagar Pre-release no baja de versión ni revierte datos.
- App Beta opcional desde `https://github.com/JLInF97/menu-compra-ha#beta` en Supervisor: nombre/panel Beta, etapa experimental y slug `menu_compra`. La rama `beta` avanza por fast-forward sin reescribir tags/releases/assets históricos. Actualizar Beta 1.1.1b1 del mismo origen conserva datos/clave/entrada. Origen Beta `04d23e60` distinto del normal `1872afc9`: no comparten `/data`, base ni clave; una entrada nueva no hereda chats ni autorización. Copiar JSON REEMPLAZA destino, no fusiona; pausar Telegram y verificar destino antes de reactivarlo. Nunca la misma entidad/chats activos en dos entradas.
- Prerelease `v1.3.0b1`, `prerelease: true`, `make_latest: false`; estable app 1.1.1/integración 1.2.1, latest y `main` no cambian. Assets: **`menu-compra-ha-1.1.2b1-instalar.zip`**, integración **1.3.0b1**, fuentes y **`SHA256SUMS`**. Canal Supervisor preferido; instalador ZIP de app local como alternativa separada. Futura promoción **app estable 1.1.2 / integración 1.3.0**, indicando ambas versiones explícitamente; ya no es una promoción solo de integración. [Guía beta](../../BETA.md) · [Publicación autónoma](../../PUBLICAR.md).
- Consultar disponibilidad y CI de la release concreta. Estas notas no acreditan publicación, CI nueva ni validación real de HA/Telegram; el historial siguiente se conserva.

## 1.2.1 · estable

- Promoción de integración 1.2.1b1 a estable: textos «Marca» en Telegram y acciones, sin migración ni cambios de datos, claves legacy `supermarket*`, protocolo o comportamiento respecto a la beta.
- Conserva las entradas por origen introducidas en beta: mismo ID y opciones para la instalación existente, selección explícita si hay varias y ninguna autorización Telegram heredada por una entrada nueva. Reconfigurar/renovar credenciales no cambia el origen silenciosamente.
- Compatible con app estable 1.1.1 y app Beta 1.1.1b1, además de los backends anteriores durante la transición. Un único dominio Core atiende todas las entradas; no hay componente separado por app.
- Copia Supervisor + JSON → integración estable 1.2.1 desde Marketplace → reinicio de Core → actualizar la misma app estable a 1.1.1. Mantener Pre-release apagado para evitar futuras betas; apagarlo no instala ni baja versiones por sí solo.
- La beta queda como versión antigua sin actualizar su rama/prerelease. Su app no cambia de identidad: no hay datos compartidos, merge ni rollback automático. [Paso seguro de app Beta a estable](https://github.com/JLInF97/menu-compra-ha/blob/main/INSTALACION.md#pasar-de-la-app-beta-a-estable): restauración opcional que reemplaza destino, Telegram pausado, verificación y Beta detenida/sin autoarranque/solo su entrada deshabilitada antes de reactivar chats estables.
- Consulta disponibilidad y CI de la release concreta; estas notas no certifican una publicación ni una nueva instalación real. Historial beta y estable anterior conservado.

## 1.2.1b1 · BETA opt-in

- Textos de selección y mensajes de Telegram/acciones actualizados de «supermercado» a «marca». Es solo un cambio visible: se conservan protocolo, claves `supermarket*` de API/JSON, datos y comportamiento; no hay migración.
- Entrega beta como GitHub Release `v1.2.1b1`, `prerelease: true`, `make_latest: false`; Marketplace/HACS descarga las fuentes del tag con `zip_release: false`. Estable 1.2.0/latest y `main` no cambian.
- Opt-in en el dispositivo del repositorio de Marketplace: habilitar primero la entidad Pre-release y después encender el interruptor, instalar 1.2.1b1 y reiniciar Core **antes** de instalar la app Beta 1.1.1b1. No cambiar Core al canal beta.
- Un único dominio `custom_components/menu_compra` atiende a estable y Beta: el código beta no está aislado de la entrada estable. La app Beta sí tiene identidad, datos, origen, clave y entrada propios. Mantener Beta sin chats; no asignar la misma entidad de bot y chats a ambas entradas simultáneamente.
- Para salir, instalar explícitamente la última integración estable y reiniciar; apagar Pre-release no hace downgrade. Detener la app Beta antes de reactivar chats estables; no hay sincronización ni rollback automático de datos. [Guía beta](https://github.com/JLInF97/menu-compra-ha/blob/beta/BETA.md).
- Entradas separadas por origen para que estable y Beta convivan: se conserva la entrada estable, su ID y sus opciones; nuevas entradas sin permisos Telegram y selección explícita si hay varias apps. Reconfigurar o renovar credenciales no permite sustituir silenciosamente el origen de una entrada.
- Consulta la release y su CI para verificar la publicación concreta. No se certifica instalación en el HA del usuario; las notas históricas siguientes se conservan.

## 1.2.0 · Telegram nativo

- Escucha de la entidad de eventos de Telegram Bot desde la propia integración, sin ZIP, blueprint ni automatización en el flujo normal.
- Activación al guardar la entidad existente y los chats permitidos en **Configurar → Telegram**; campos vacíos desactivan la escucha. No hay otro bot/receptor, token, URL o clave que introducir en el flujo habitual de HA OS.
- Tras actualizar el componente y reiniciar Core, las opciones ya autorizadas se conservan y la escucha arranca automáticamente, sin nueva autorización del bot. Un grupo autorizado permite comandos a todos sus miembros.
- Snapshots de eventos, cola acotada y parada/limpieza al desactivar o descargar la entrada; callbacks, nonces y deduplicación compartidos entre el listener nativo y `menu_compra.telegram_update` legacy.
- Se conservan el blueprint en su ruta Git estable y la acción legacy por compatibilidad 1.1.x. Se recomienda desactivar **solo la antigua automatización Telegram de Menú y Compra**, nunca las de otros usos. No se borran ni modifican automáticamente automatizaciones.
- Para restaurar JSON: desactivar Telegram desde sus opciones y reactivarlo tras verificar los datos, evitando escrituras concurrentes. Las comprobaciones de identidad y la escritura no son atómicas.

La **app sigue en 1.1.0**, con la misma interfaz y funciones; no necesita actualizarse para este cambio. Distribución del componente por repositorio personalizado HACS/Marketplace de tipo **Integración**, con ZIP manual **1.2.0** como alternativa, no requisito. Core mínimo **2026.11.1**. Estas notas no certifican publicación, CI nueva ni instalación real de HA/Telegram.

## 1.1.1 · HACS / Marketplace (histórico)

- Instalación y actualizaciones como repositorio personalizado de tipo Integración.
- Metadatos `hacs.json` y marca local de la integración con el diseño ya aprobado.
- Guía de instalación separada de las instrucciones técnicas y de Telegram.
- Descarga desde el tag de GitHub: solo el componente de Home Assistant; la aplicación y el blueprint opcional se instalan por separado.
- Requiere Home Assistant Core 2026.11.1 o posterior.

Esta entrega no cambia la lógica de la integración ni el protocolo del bridge. La aplicación permanece en **1.1.0**: no necesita actualizarse ni modificar datos, claves, entradas o automatizaciones para utilizar Marketplace.

## 1.1.0 · Enlace automático

- Descubrimiento y actualización de la conexión mediante Supervisor, sin introducir URL ni copiar claves en Home Assistant OS.
- Identidad de la instalación obtenida de Supervisor, sin host local o prefijo de repositorio fijos.
- Conservación de las opciones Telegram y de la desactivación explícita de la conexión.
- Configuración manual avanzada para entornos sin Supervisor.

El enlace automático configura la conexión, no autoriza chats de Telegram ni instala el código del componente desde la aplicación.

## 1.0.0 · Base estable

- Acciones de menú y compra de Home Assistant y control mediante la integración Telegram Bot existente.
- Una única base de datos en la aplicación y conexión de máquina autenticada independiente de Ingress.
