# Instalación y actualización de Menú y Compra

> **BETA opt-in en esta rama: app 1.1.1b1 · integración 1.2.1b1. Pendiente de validación y publicación.** Para probar, sigue **[BETA.md](BETA.md)**, no los pasos estables de abajo: copia Supervisor + exportación JSON estable → integración beta primero → reinicio de Core → instalar otra app marcada Beta desde `https://github.com/JLInF97/menu-compra-ha#beta` → restaurar una **copia** JSON solo en ella.
>
> Marketplace: **Dispositivos y servicios → Marketplace → dispositivo del repositorio → habilitar la entidad Pre-release y después encender su interruptor**; selecciona `v1.2.1b1`. No cambies el canal de Core. La integración beta afecta al único dominio Core, incluidas las entradas estables; solo la app tiene almacenamiento/identidad/bridge/entrada separados. Mantén Beta **sin chats**; no autorices la misma entidad y chats simultáneamente en estable y Beta. Para volver, instala explícitamente la integración estable y reinicia: apagar Pre-release no hace downgrade.

**Guía estable que sigue: app 1.1.0 · integración 1.2.0 · Home Assistant Core mínimo 2026.11.1 para la integración.**

Esta guía distingue la aplicación que guarda los datos del componente que la conecta con Home Assistant. La app se instala desde la **tienda de aplicaciones**; la integración se instala desde el **Marketplace**, sucesor integrado de HACS. Telegram es opcional y viene en la integración **1.2.0**, sin ZIP, blueprint ni automatización en el flujo normal.

## Qué necesitas y qué se instala

- **Home Assistant OS**, arquitectura **amd64** o **aarch64**, con Supervisor y tienda de aplicaciones. Home Assistant Container por sí solo no instala estas apps; tampoco se declara soporte de 32 bits.
- Usuario administrador para instalar y reiniciar Core. Para la alternativa ZIP, acceso a archivos mediante Samba share o Terminal & SSH.
- Internet para obtener los paquetes y construir la app desde `Dockerfile` (imagen Python y dependencias). No se distribuye una imagen precompilada. Una vez instalada, la interfaz local no necesita Telegram ni servicios de IA.
- **Core 2026.11.1 o posterior** para la integración y su escucha Telegram nativa. Core 2026.11 ya incorpora **Marketplace**: no descargues ni instales la antigua integración personalizada HACS.

| Elemento | Origen recomendado | Destino | Qué no instala |
| --- | --- | --- | --- |
| App **1.1.0** | Repositorio de la tienda de aplicaciones | App administrada por Supervisor, con su `/data` privado | No escribe el componente en `/config`. |
| Integración **1.2.0** | Repositorio personalizado en Marketplace, tipo **Integración** | `/config/custom_components/menu_compra/` | No descarga la app ni el blueprint. |
| Telegram nativo | Incluido en la integración **1.2.0** | Configurar → Telegram: entidad de eventos y chats permitidos | No crea otro bot ni autoriza chats automáticamente. No necesita blueprint. |

La URL es la misma en las dos tiendas, pero son **operaciones distintas**:

```text
https://github.com/JLInF97/menu-compra-ha
```

Se distribuye como proyecto comunitario añadido por enlace; **no se afirma su inclusión ni aprobación en el catálogo global**. Revisa el código y el autor antes de instalar: el componente se ejecuta dentro de Home Assistant con los permisos de este.

## Instalación nueva

### 1. Instalar e iniciar la app 1.1.0

1. Abre **Ajustes → Aplicaciones → Instalar aplicación**. En versiones antiguas: **Ajustes → Complementos → Tienda de complementos**.
2. En **⋮ → Repositorios**, añade la URL anterior. Puedes usar [Añadir repositorio de aplicaciones](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FJLInF97%2Fmenu-compra-ha).
3. Busca **Menú y Compra**, comprueba la versión **1.1.0** y pulsa **Instalar**. El Supervisor construye la imagen en tu equipo; espera a que termine.
4. Pulsa **Iniciar**, revisa **Registro**, activa **Mostrar en la barra lateral** y abre **Interfaz web**. Comprueba **Iniciar al arrancar** si quieres mantener el inicio automático.
5. Comprueba que puedes abrir Menú, Compra y Productos. El catálogo empieza sin productos ni precios de ejemplo.

No hay campos de conexión obligatorios ni puertos que abrir. El acceso web utiliza **Ingress**. El icono propio aparece dentro de la app, como favicon/acceso directo y en la ficha de la tienda; la barra lateral de HA sigue usando el icono MDI declarado por la app, no una sustitución de la interfaz de Home Assistant.

### 2. Instalar la integración 1.2.0 mediante Marketplace

1. Abre **Ajustes → Marketplace**. Acepta su advertencia de contenido comunitario si es la primera vez.
2. Pulsa **Añadir desde enlace** (*Add from link*, arriba a la derecha).
3. Introduce `https://github.com/JLInF97/menu-compra-ha` y pulsa **Añadir**. Si el diálogo pide **Tipo**, elige **Integración**, no app ni otro tipo de contenido.
4. Si aún no has conectado GitHub, sigue el inicio de sesión por dispositivo que ofrece Marketplace: autoriza la conexión en GitHub y vuelve a HA. No escribas una contraseña de GitHub en la app ni compartas códigos o tokens. Esta conexión consulta información pública, no necesita acceso a repositorios privados.
5. Abre la ficha **Menú y Compra**, selecciona **Instalar** y revisa la versión **1.2.0** antes de confirmar.
6. **Reinicia Home Assistant Core**, aunque la descarga haya terminado o se haya abierto el asistente. Reiniciar solo Menú y Compra no carga el componente en Core.

Accesos directos oficiales de My Home Assistant: [Abrir Marketplace](https://my.home-assistant.io/redirect/marketplace_browse/) · [Abrir este repositorio, tipo Integración](https://my.home-assistant.io/redirect/marketplace_repository/?owner=JLInF97&repository=menu-compra-ha&category=integration). Si el enlace no añade el repositorio, sigue los pasos manuales anteriores.

**Límite de la descarga:** HACS/Marketplace gestiona únicamente **`custom_components/menu_compra`**. No copia `blueprints/` ni instala la app de Supervisor. La escucha Telegram viene dentro del componente y no necesita importar ninguna automatización. La integración sigue siendo personalizada, no una integración oficial de Core.

### 3. Comprobar el enlace automático

1. Con la app iniciada y Core reiniciado, abre **Ajustes → Dispositivos y servicios**.
2. Comprueba la entrada **Menú y Compra**. Con una única app descubierta se crea automáticamente: **no necesitas introducir URL ni copiar claves**. Si hay varias instalaciones, elige la que contiene tus datos.
3. Si aún no aparece, abre **Añadir integración → Menú y Compra** para consultar los descubrimientos. Antes de crear nada de nuevo, revisa si ya existe una entrada.
4. Ejecuta una lectura en **Herramientas para desarrolladores → Acciones**, seleccionando la entrada de Menú y Compra:

```yaml
action: menu_compra.get_shopping
data:
  config_entry_id: ID_DE_TU_ENTRADA_MENU_COMPRA
```

El identificador del ejemplo es un marcador, no el ID del bot Telegram. Verifica que el resultado coincide con la compra de la app abierta por Ingress.

En una app nueva bajo Supervisor, la conexión se activa y genera una clave persistente al iniciar. Los ajustes anteriores se conservan: si estaba desactivada, pulsa **Datos y ajustes → Conectar con Home Assistant → Activar** solo si quieres utilizarla. El estado **`announced` significa únicamente que Supervisor aceptó el anuncio**, no que Core haya cargado la entrada. Comprueba también la entrada y la lectura real.

La app no instala código en `/config`. No publiques el puerto 8099, no actives `host_network`, no uses la URL larga de Ingress como origen de la integración y no amplíes permisos `hassio_api`/`homeassistant_api` para enlazarla.

### 4. Telegram, solo si lo quieres

Puedes usar la app y las acciones HA sin Telegram. Si lo activas, reutiliza tu integración **Telegram Bot existente**, sin crear un segundo bot ni otro receptor/polling y sin copiar su token a Menú y Compra.

1. Abre **Ajustes → Dispositivos y servicios → Menú y Compra → Configurar → Telegram**. Selecciona la entidad **`event.…`** de tu Telegram Bot existente y configura explícitamente los **IDs de chats permitidos**.
2. Telegram Bot de HA también debe permitir esos chats. Autorizar un grupo permite iniciar comandos a **todos sus miembros**: no equivale a una lista de usuarios individuales.
3. Guarda las opciones. La **escucha nativa se activa automáticamente**: no importes ZIP ni blueprint ni crees una automatización. Dejar entidad/chats vacíos desactiva Telegram; en particular una lista de chats vacía nunca autoriza a nadie.
4. Envía `/menuc`, `/compra` y `/menu` en un chat permitido y comprueba que ves los mismos datos que en Ingress y que la respuesta llega al bot/chat/tema correctos.

**Si vienes de 1.1.x:** entidad y chats autorizados se conservan; al cargar 1.2.0 después del reinicio, la escucha empieza sin importar nada ni autorizar de nuevo el bot. Recomendamos desactivar **solo tu antigua automatización Telegram de Menú y Compra**. No toques las demás automatizaciones del bot. El blueprint y `menu_compra.telegram_update` siguen por compatibilidad y comparten router, nonces y deduplicación con la escucha nativa para evitar doble escritura/respuesta dentro de sus límites volátiles. No se borra ni modifica ninguna automatización automáticamente. El [anexo histórico](HA_TELEGRAM.md#anexo-opcional-histórico-blueprint-11x) conserva la alternativa antigua; no es una dependencia. Su [YAML histórico se mantiene en la ruta Git estable](https://github.com/JLInF97/menu-compra-ha/blob/main/blueprints/automation/menu_compra/telegram.yaml).

Consulta [HA_TELEGRAM.md](https://github.com/JLInF97/menu-compra-ha/blob/main/HA_TELEGRAM.md) para comandos, temas, deduplicación, confirmaciones, acciones y límites de seguridad. Telegram necesita Internet y recibe el contenido de los mensajes; desactivarlo no impide usar la interfaz local.

## Adoptar una integración copiada manualmente

Esto cambia **quién actualiza los archivos del componente**, no la instalación de la app ni sus datos.

1. Exporta un JSON desde la app y crea una copia de Home Assistant que incluya la app y la configuración de la integración. Protege las copias: las completas pueden contener secretos.
2. Conserva la carpeta **`/config/custom_components/menu_compra/`**, la entrada **Menú y Compra** y su dominio **`menu_compra`**. **No borres primero la carpeta** para hacer sitio a Marketplace.
3. Añade el repositorio a Marketplace como **Integración** siguiendo los pasos anteriores e instala **1.2.0**. Permite que gestione/sustituya los archivos de ese mismo componente. Si ya lo muestra instalado, comprueba su versión y utiliza la actualización o reinstalación de la ficha si procede.
4. **Reinicia Core** y comprueba la entrada existente, su `config_entry_id`, opciones Telegram y una lectura. No hace falta volver a añadir la integración.
5. Comprueba Telegram nativo con la entidad/chats conservados. Desactiva solo la antigua automatización Telegram de Menú y Compra si existía; deja intactas las demás. No hace falta importar ni actualizar el blueprint.

**No borres ni edites a mano `/config/.storage`, la base SQLite, `/data`, la clave, la entrada ni las automatizaciones.** No desinstales la app ni recrees la integración para que la reconozca Marketplace. Ante un conflicto de instalación, conserva las copias y revisa los registros antes de eliminar nada.

## Actualizar

### Si ya tienes la app 1.1.0

**No hay una app 1.2.0 que instalar para este cambio.** Actualiza únicamente la integración a **1.2.0**, mediante Marketplace o el ZIP alternativo, y **reinicia Core**. Conserva la app 1.1.0, su almacenamiento y su origen. Verifica el enlace y los datos después. Telegram arranca automáticamente si ya había entidad y chats autorizados; desactiva solo la antigua automatización Telegram de Menú y Compra. No cambies las demás automatizaciones ni crees otra.

Las actualizaciones gestionadas por Marketplace aparecen en **Ajustes → Actualizaciones**. Lee sus notas, realiza copia antes de instalar y reinicia Core después de actualizar el componente. La actualización del componente no actualiza por sí sola el blueprint ni la app.

### Actualizar desde 1.0.0

1. Exporta JSON y crea una copia completa de HA que incluya la app y la configuración de la integración.
2. **Primero actualiza la integración a 1.2.0** (adopta la copia manual mediante Marketplace, o sustituye el componente con su ZIP) y **reinicia Core**. Admite los backends 0.6.0/1.0.0/1.1.0 durante la transición.
3. **Después actualiza la misma app a 1.1.0 desde su origen actual**. Si es del repositorio, usa Actualizar en su ficha. Si es local, sustituye la carpeta completa por el instalador 1.1.0, busca actualizaciones y pulsa Actualizar.
4. No cambies el slug `menu_compra`, no desinstales ni borres `/data`. Conserva clave y entrada: para la misma instalación se mantienen ID, entidad Telegram, chats y opciones. No borres automatizaciones; desactiva solo la antigua de Telegram de Menú y Compra al pasar a la escucha nativa. Una entrada manual con el mismo origen puede adoptarse; una que apunta a otra app necesita resolver el conflicto explícitamente.
5. Se respeta el estado anterior del bridge, incluido **`enabled: false`**. Pulsa **Activar** en Datos y ajustes solo si deseas enlazar; sin rellenar URL ni clave.
6. Comprueba menú, compra, catálogo y precios por Ingress, la versión de cada pieza y una lectura HA antes de volver a usar escrituras Telegram.

SQLite permanece en versión **4**, el JSON en **3** y el protocolo de máquina en **v1**. Se conservan las funciones de la interfaz y las antiguas recetas por compatibilidad; «Sin categoría» se unifica con «Sin especificar» sin perder productos. No regeneres credenciales ni recrees entradas como método de actualización.

## Alternativa manual con ZIP

Consulta los archivos disponibles en [Releases](https://github.com/JLInF97/menu-compra-ha/releases). Los nombres diferencian cada entrega; esta guía no certifica una publicación nueva ni modifica las entregas históricas 1.0.0.

| Paquete | Uso |
| --- | --- |
| **[`menu-compra-ha-1.1.0-instalar.zip`](https://github.com/JLInF97/menu-compra-ha/releases/download/v1.1.0/menu-compra-ha-1.1.0-instalar.zip)** | Instalador de la **app**, con `menu_compra/` directamente en la raíz. Se conserva en la release 1.1.0; no hay que buscar una app 1.2.0. |
| **`menu-compra-ha-1.2.0-integracion.zip`** | Alternativa a Marketplace: componente HA y guías; incluye el blueprint histórico 1.1.x, sin que debas importarlo para Telegram nativo. |
| **`menu-compra-ha-1.2.0.zip`** | Fuentes completas, pruebas y herramientas. La app incluida sigue siendo **1.1.0**. No se copia todo el ZIP a HA. |

### App local desde ZIP 1.1.0

1. Descomprime el instalador y copia **`menu_compra/` completa** a **`/local_apps/menu_compra/`**, mediante Terminal & SSH o el recurso Samba **`local_apps`**. En instalaciones antiguas usa **`/addons/menu_compra/`** o Samba **`addons`** si es el directorio que exponen. No instales en ambas rutas.
2. Comprueba que **`Dockerfile`** (sin extensión, D mayúscula) y **`config.yaml`** están juntos en la raíz de esa carpeta. No copies solo `app/`, no añadas otro nivel `menu_compra/menu_compra/` y no pongas la app en `/config`.
3. Abre la tienda de apps, pulsa **⋮ → Buscar/Comprobar actualizaciones** y recarga la página. Busca Menú y Compra en **Aplicaciones locales**.
4. Instala e inicia si es nueva; si actualizas la misma app, pulsa **Actualizar**, sin desinstalar. Para actualizar una app local se necesita una versión superior en `config.yaml`: si ya usas 1.1.0, esta entrega no requiere reconstruirla.
5. Revisa Registro y la interfaz, activa Mostrar en la barra lateral y verifica los datos. `run.sh` debe conservar finales **LF**, no CRLF.

El ZIP 0.1.0 omitía `Dockerfile`; las entregas posteriores corrigieron ese defecto. Un error **«dockerfile is missing»** exige comprobar el contenido del instalador y sustituir la carpeta de código completa, **no ejecutar `ha supervisor repair`**, ni desinstalar ni borrar datos.

### Integración desde ZIP 1.2.0

1. Descomprime `menu-compra-ha-1.2.0-integracion.zip`.
2. Fusiona su carpeta `custom_components/` con `/config/custom_components/`, de modo que exista **`/config/custom_components/menu_compra/manifest.json`**. No añadas un directorio con el nombre del ZIP ni una segunda carpeta `custom_components` anidada.
3. No copies `blueprints/` ni crees automatizaciones para el flujo normal: Telegram nativo ya está en el componente. El YAML incluido es solo compatibilidad histórica 1.1.x, descrita en el anexo de la guía Telegram.
4. **Reinicia Core** y comprueba la entrada y una lectura. Para actualizaciones manuales posteriores, sustituye los archivos del mismo componente, sin borrar su configuración.

No mezcles gestores de archivos en paralelo: si adoptas Marketplace, deja que gestione las siguientes versiones del componente. El blueprint histórico, si se conserva, queda fuera de Marketplace y no es necesario para Telegram nativo.

## Migrar de app local a app del repositorio

**No es una actualización en el mismo sitio.** Supervisor trata ambos orígenes como apps distintas: tienen identificadores y **dos `/data` separados**, con bases y claves independientes. Añadir el repositorio no mueve tus datos ni convierte la app local en la del repositorio. Puedes seguir usando y actualizando la local.

Si decides cambiar:

1. Exporta JSON de la app de origen y crea copia HA incluyendo sus datos. Guarda aparte la entidad y los IDs de chats (opciones, no secretos), vacía los campos de **Configurar → Telegram** para desactivar la escucha y espera a que termine cualquier acción en curso. Evita ediciones/acciones concurrentes durante la restauración; si conservas una automatización legacy, mantenla desactivada también.
2. Instala e inicia la app del repositorio **sin borrar la local**. Restaura el JSON en el destino elegido: **reemplaza sus datos, no los mezcla**. El JSON no contiene las claves ni traslada la conexión.
3. Comprueba en el destino menú, compra, catálogo, precios y cantidades por Ingress.
4. Resuelve explícitamente la selección/conflicto de instalación en la integración. No se sustituye una entrada que apunta a otra app en silencio ni se elige la primera automáticamente.
5. Comprueba el `config_entry_id` y los datos de destino antes de volver a configurar entidad y chats en **Configurar → Telegram** para reactivar la escucha; abre un panel nuevo. No supongas que dos apps del mismo nombre comparten identidad u opciones.
6. Conserva el origen y las copias hasta verificar el destino. No desinstales para resolver una ambigüedad.

La selección normal bajo Supervisor no pide URL ni clave. Docker sin Supervisor, desarrollo y casos especiales tienen [configuración manual avanzada](https://github.com/JLInF97/menu-compra-ha/blob/main/ENLACE_AUTOMATICO.md#arquitectura-y-configuración-manual-avanzada), no es un requisito de la instalación habitual.

## Copias y recuperación

- Exporta JSON desde Datos y ajustes y guárdalo fuera de HA antes de actualizar/restaurar. Contiene datos domésticos, **no el instalador ni los secretos de conexión**.
- Crea también una copia HA que incluya la app y la configuración de la integración. `/data/menu_compra.sqlite3` es persistente; `backup: cold` detiene temporalmente la app para copiar SQLite coherentemente. No copies una base en uso ignorando su WAL.
- Las copias completas pueden incluir las claves de app/HA. Trátalas como secretos; una copia antigua puede recuperar una clave anterior. No publiques archivos `.storage`, claves ni URLs de Ingress.
- Restaurar JSON reemplaza todos los datos compartidos. Avisa al resto de usuarios; guarda aparte entidad y chats (no son secretos), vacía **Configurar → Telegram** y espera a que termine cualquier acción en curso. Evita escrituras concurrentes y mantén apagada cualquier automatización legacy de Menú y Compra. Las comparaciones de identidad y la escritura no son atómicas: comprueba los datos antes de reactivar entidad/chats y abre un panel nuevo. Consulta [copias, límites y restauración](https://github.com/JLInF97/menu-compra-ha/blob/main/menu_compra/DOCS.md#persistencia-copias-y-restauración).
- Ante una actualización fallida, conserva registros sin secretos y restaura una copia compatible. No uses desinstalar/reinstalar ni instalar una versión anterior a ciegas como sustituto de la recuperación.

## Diagnóstico de instalación

| Síntoma | Comprobación |
| --- | --- |
| No encuentro HACS | En Core 2026.11.1 usa **Ajustes → Marketplace**. No instales el HACS antiguo. |
| Marketplace no encuentra Menú y Compra | Añade la URL completa desde **Añadir desde enlace** y conecta GitHub si lo solicita. Es un repositorio personalizado, tipo **Integración**, no una búsqueda garantizada en el catálogo global. |
| Marketplace instaló el componente pero Telegram no responde | Comprueba versión **1.2.0**, reinicio de Core y **Configurar → Telegram**: entidad event y chats permitidos. No necesitas descargar un ZIP ni importar un blueprint. Telegram Bot también debe permitir esos chats. |
| La app no aparece en la tienda | Añade el repositorio a la **tienda de apps**, no solo a Marketplace. Para la local, revisa ruta, arquitectura y `config.yaml`; busca actualizaciones, recarga y consulta el registro del Supervisor. |
| Falla la construcción de la app | Revisa espacio y acceso a Docker Hub/PyPI en el registro del Supervisor. No hace falta `BUILD_FROM`, `build.yaml`, Bashio ni S6. |
| No aparece la integración o sigue una versión antigua | Comprueba `/config/custom_components/menu_compra/manifest.json`, versión 1.2.0, registros y **reinicio de Core**. No reinstales Supervisor. |
| No aparece la entrada automática / servidor no disponible | Comprueba app 1.1.0 iniciada, integración 1.2.0, Core reiniciado y conexión activada. Deja actuar los reintentos o consulta Añadir integración. `announced` no confirma carga en Core. No abras puertos ni regeneres claves para arreglar red. |
| Varias apps o datos vacíos | Revisa qué app has abierto y cuál está enlazada. Local y repositorio no comparten `/data`; elige explícitamente. |
| Telegram no responde | Revisa entidad `event`, chats en ambas integraciones y registros del componente nativo; no requiere automatización. Prueba `/menuc` después de guardar las opciones; consulta la guía Telegram. |
| Error después de una escritura | Consulta compra/menú antes de repetir: puede haber escrito aunque se haya perdido la respuesta. No se reintentan escrituras automáticamente. |
| 403 al abrir una IP/puerto | Es una protección de producción: entra por Ingress; no actives modo DEV como solución. |
| Recursos antiguos o API manual fallida | Recarga el navegador. Dentro del iframe usa URLs relativas `api/...` y, para mutaciones, `X-Menu-Compra: 1`; no compartas la URL de Ingress. |

[Estados de descubrimiento, desactivación y rotación](https://github.com/JLInF97/menu-compra-ha/blob/main/ENLACE_AUTOMATICO.md#estados-y-diagnóstico) · [Diagnóstico de uso](https://github.com/JLInF97/menu-compra-ha/blob/main/menu_compra/DOCS.md#resolución-de-problemas).

## Desarrollo local, separado de Home Assistant

No necesitas este apartado para instalar. Las fuentes requieren **Python 3.11 o posterior**; el contenedor usa Python 3.12. En Windows, `iniciar-local.cmd` requiere `uv`, prepara dependencias y guarda pruebas en `datos-locales/`, separado de HA.

Desde la raíz de las fuentes, Linux/macOS o shell POSIX:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r menu_compra/requirements.txt
MENU_COMPRA_DEV=1 MENU_COMPRA_DATA_DIR="$PWD/.local-data" \
  python -m uvicorn app.main:app --app-dir menu_compra \
  --host 127.0.0.1 --port 8099 --no-proxy-headers
```

Windows PowerShell (ajusta el selector de Python a tu versión instalada):

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r menu_compra/requirements.txt
$env:MENU_COMPRA_DEV = "1"
$env:MENU_COMPRA_DATA_DIR = Join-Path $PWD ".local-data"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir menu_compra --host 127.0.0.1 --port 8099 --no-proxy-headers
```

Abre <http://127.0.0.1:8099/>; `GET /api/health` comprueba salud y Ctrl+C detiene el proceso. `.local-data/` está excluido de Git. **`MENU_COMPRA_DEV=1` desactiva la restricción de Ingress, no añade autenticación y no debe usarse en HA ni con escucha pública `0.0.0.0`.** No expongas el servidor de desarrollo a la red.

Para pruebas básicas: `python -m pip install --require-hashes -r requirements-ci.lock` y `python -m pytest -q`. El procedimiento completo, empaquetado y ejecución desde ZIP están en [PRUEBAS.md](https://github.com/JLInF97/menu-compra-ha/blob/main/PRUEBAS.md). Los paquetes de desarrollo se generan en `build/dist`, no sobre entregas históricas.

## Evidencias y referencias oficiales

La [CI histórica de 1.1.0](https://github.com/JLInF97/menu-compra-ha/actions/runs/45472915668) no es una CI nueva de 1.2.0. Consulta los resultados propios de cada commit en [Actions](https://github.com/JLInF97/menu-compra-ha/actions) y las notas de cada release. Las fixtures, pruebas locales y Docker arm64/QEMU no certifican una instalación real Core/Supervisor/Telegram ni hardware aarch64. La confirmación manual histórica de 1.0.0 no valida estos cambios. Consulta [VERIFICACION.md](https://github.com/JLInF97/menu-compra-ha/blob/main/VERIFICACION.md); las entregas 1.0.0 no cambian.

Los pasos se contrastan con estas referencias oficiales, no con una prueba de instalación real realizada por esta guía:

- [Marketplace: repositorios personalizados, GitHub y actualizaciones](https://www.home-assistant.io/integrations/marketplace/).
- [Transición de HACS al Marketplace](https://www.hacs.xyz/docs/marketplace/).
- [Instalación e importación oficial de blueprints](https://www.home-assistant.io/docs/automation/using_blueprints/) (solo para el anexo histórico 1.1.x).
- [My Home Assistant: definición de los enlaces de redirección](https://github.com/home-assistant/my.home-assistant.io/blob/main/redirect.json).
- [Apps locales: carpeta, instalación y actualización de la tienda](https://contributors.home-assistant.io/apps/first-app/).
- [Configuración](https://contributors.home-assistant.io/apps/reference/configuration/) · [Ingress](https://contributors.home-assistant.io/apps/guides/ingress/) · [Dockerfile](https://contributors.home-assistant.io/apps/guides/dockerfile/) · [Entorno](https://contributors.home-assistant.io/apps/reference/environment/).
