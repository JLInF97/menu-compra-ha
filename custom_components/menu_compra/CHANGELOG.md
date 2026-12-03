# Cambios de la integración Menú y Compra

## Sin publicar · Supermercado → Marca

- Textos de selección y mensajes de Telegram/acciones actualizados de «supermercado» a «marca». Se conservan el protocolo, las claves de API, los datos y el comportamiento.
- Desarrollo local pendiente de publicación; no hay una nueva versión en GitHub/HACS.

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
