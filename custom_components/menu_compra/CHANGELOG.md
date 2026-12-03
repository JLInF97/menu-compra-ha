# Cambios de la integración Menú y Compra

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
