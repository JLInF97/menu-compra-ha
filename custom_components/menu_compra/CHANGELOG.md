# Cambios de la integración Menú y Compra

## 1.1.1 · HACS / Marketplace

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
