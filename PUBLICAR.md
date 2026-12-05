# Promover una beta probada: integración y app

Este procedimiento es **sólo para el mantenedor `JLInF97`**, después de probar la beta en su Home Assistant y **autorizar expresamente la publicación estable**. Publicar ahora sólo una beta no autoriza ejecutar `publish`: los comandos siguientes son para ese momento futuro. No necesita Hermes ni scripts privados. El programa público `tools/promote_beta.py` sólo usa la biblioteca estándar, Git y la API GitHub: no requiere pip, PyYAML ni instalar las dependencias de la app.

## Qué publica y cuándo cambia main

- Integración **`v1.3.0b2` → `v1.3.0`**, manifiesto **`1.3.0`**, y app **`1.1.2b2` → `1.1.2`**. La beta debe tener **tag y prerelease ya públicos con la reparación de dependencias incluida**; no se puede retocar un tag/asset antiguo para incorporar el arreglo.
- Para esta beta es **obligatorio `--app-stable-version 1.1.2` en `prepare`, `publish` y `verify`**, incluidas las repeticiones. La base de la versión beta de app debe coincidir y superar la app de main. Un argumento omitido, distinto, prefijado con `v` o prerelease bloquea la operación. Las versiones de app e integración son independientes.
- La app corrige producción mediante requirements y **lock transitivo completo con hashes**, incluido el pin OTel **1.45.2**, y Dockerfile. La promoción no recalcula dependencias ni modifica código funcional, BD, API o interfaz: **preserva exactamente los bytes probados de beta**, salvo los cambios deterministas descritos abajo. SQLite 4, JSON 3 y bridge v1 no cambian.
- La integración **1.3.0** sigue admitiendo app anterior **1.1.1**, app Beta **1.1.2b2** y futura estable **1.1.2**. `requires_app_update: true` describe que esta entrega incluye la reparación de app; no significa que la integración rechace la app anterior.
- `prepare` crea **un único commit sobre el tag beta, en tu rama candidata**. Cambia versión y `documentation` del manifiesto a `blob/main/HA_TELEGRAM.md`; restaura app normal: `name`/`panel_title` **Menú y Compra**, `stage: stable`, URL sin `#beta`, versión 1.1.2 y **mismo slug `menu_compra`**; restaura nombre/URL normales de `repository.yaml`, conservando los demás campos. Actualiza el literal `VERSION`, docstring, versiones de recursos/pie y guías actuales, conserva literalmente las guías beta como historia y añade changelogs sin borrar entradas anteriores.
- **La app candidata no debe ser igual a main**: debe ser igual a la beta corregida salvo esas transformaciones exactas. No se admiten edits extra del candidato, tampoco de requirements, lock, Dockerfile o archivos de BD/API. La rama Supervisor **`beta` / `#beta`**, sus tags, releases y assets no se tocan.
- `prepare` normal sube **únicamente esa rama candidata**, nunca `main`. `prepare --no-push` ni siquiera escribe en GitHub: crea el commit y el estado locales y consulta GitHub en lectura.
- `publish` exige CI nueva del **mismo SHA, rama candidata y evento push**; no acepta main, tags, otro commit o PR. Exige los **cinco jobs de Pruebas**, incluidos **contenedores de producción Linux amd64 y arm64**, y **el job HACS oficial**. Descarga artefactos Python 3.14, Core y ambos contenedores, comprueba pasos, JUnit/JSON, Chromium, CRC, hashes y blobs Git. El instalador se compara con el **árbol candidato actual completo**, incluido el nuevo lock, no con la app antigua de main. No hay exenciones nuevas, `--skip-ci`, `--force` ni sustitución por pruebas locales. Sólo conserva el skip QEMU no aplicable a amd64 ya previsto por CI.
- Crea **un tag y una release nuevos**, con **`menu-compra-ha-1.3.0-integracion.zip`**, **`menu-compra-ha-1.3.0.zip`**, **`menu-compra-ha-1.1.2-instalar.zip`** y **`SHA256SUMS`** para los tres ZIP; descarga y verifica cada asset tras subirlo. **Nunca sustituye ni vuelve a publicar un instalador histórico con su mismo nombre.**
- Primero publica la **integración Core compatible** con `prerelease: false`, `make_latest: true` y comprueba bytes públicos. **Sólo entonces avanza `main` por fast-forward, `force: false`, al mismo candidato aprobado por CI**. Desde ese momento Supervisor puede ofrecer app 1.1.2 por la URL normal. Hay un intervalo breve entre Core publicado y main avanzado: no lo interrumpas voluntariamente.
- Protege **main/latest** hasta esa fase, todos los tags/releases/assets históricos y **la rama Supervisor `beta`** durante toda la promoción. El snapshot se toma en `prepare`, **después de publicar la nueva beta corregida**. No convierte `#beta` a estable. Comparar bytes puede consumir tiempo y cuota GitHub. Estado sin credenciales en **`build/promotion-1.3.0.json`**, ignorado por Git: consérvalo.

## 1. Requisitos y autenticación

Instala **Git** y **Python 3.14**. Alternativa: instala **uv**, que selecciona Python 3.14 explícitamente; no dependas de qué `python` o `pip` venga primero en PATH. Para el CLI no necesitas instalar dependencias. Para ejecutar la suite local usa el lock con hashes como se indica más abajo.

En este PC Windows se puede reutilizar la sesión existente de **Git Credential Manager (GCM)**. El programa consulta GCM en memoria, verifica `/user` = `JLInF97` y el permiso `push` del repositorio, y usa un correo GitHub **noreply** en el commit. No cambia tu configuración global Git. Si necesitas iniciar sesión, hazlo **en la interfaz oficial de Git/GCM**, por ejemplo con `git credential-manager github login`, antes de preparar. No pegues contraseñas o tokens en conversaciones, argumentos de comandos, documentos o archivos del repositorio.

En otro sistema puedes usar GCM o una variable **`GH_TOKEN`** (`GITHUB_TOKEN` también se admite), suministrada por tu gestor de secretos/sesión. Debe pertenecer a `JLInF97`, tener acceso a **este repositorio**, lectura de **Actions**, y escritura de **Contents** (tags, releases y ramas). Un token clásico necesita `repo` o el alcance equivalente apropiado; el programa comprueba identidad y permisos efectivos y GitHub aplica sus scopes. No imprime ni guarda tokens y elimina Authorization al seguir redirecciones de descarga. Un fallo de permisos bloquea la operación; **no amplíes scopes ni desprotejas main a ciegas**.

El origin de lectura y escritura debe ser exactamente `JLInF97/menu-compra-ha`, por HTTPS o SSH canónico, sin credenciales incrustadas. Usa un **clon de trabajo limpio**. `main` debe ser antecesor estable de la beta, con latest coherente; `hacs.json` y ambos workflows deben seguir iguales a main, sin rebajar gates. La app y los nombres/URL de `repository.yaml` sí pueden diferir de main con el objetivo app explícito y las validaciones anteriores.

## Probar la app Beta antes de decidir la promoción

Supervisor no selecciona canal por el indicador prerelease de GitHub. Añade exactamente `https://github.com/JLInF97/menu-compra-ha#beta` en **Ajustes → Aplicaciones → Instalar aplicación → ⋮ → Repositorios**. Instala/inicia **Menú y Compra (beta) 1.1.2b2**, revisa Registro y abre Ingress. Su config lleva `stage: experimental`, nombres Beta y el mismo slug `menu_compra`. **El hash de repositorio incluye `#beta`**: es otra identidad/instalación, con `/data`, base, origen, clave bridge y entrada propios. No cambies el slug para simular una separación ni prometas datos compartidos.

Haz **copia completa Supervisor + exportación JSON de la estable y de Beta**. Si quieres probar tus datos, restaura **una COPIA** en Beta: **JSON REEMPLAZA todo el destino, no mezcla**; no contiene instalador ni claves/opciones de conexión. No hay sincronización ni rollback automático; si ambas bases cambian, hay que elegir cuál conservar. Pausa escritores/Telegram y espera acciones en curso antes de exportar/restaurar. Nunca la misma entidad/chats activos en ambas entradas.

Para probar la integración, añade la URL normal a **Marketplace → Añadir desde enlace**, tipo Integración. En el dispositivo del repositorio **habilita primero la entidad Pre-release** (deshabilitada por defecto), enciéndela, selecciona/instala expresamente **1.3.0b2** y **reinicia Core**. HACS existente tiene la opción equivalente; no instales el HACS antiguo en Core 2026.11. La integración usa un único dominio `custom_components/menu_compra`, **no es una segunda sandbox** y atiende los orígenes autorizados. No cambies Core al canal beta. Puedes probar Telegram de integración con app estable 1.1.1 sin instalar otra app; no obtiene por ello el arreglo de dependencias de la app Beta.

## 2. Windows PowerShell

Abre PowerShell en la carpeta donde quieres trabajar. Para un clon nuevo:

```powershell
git clone https://github.com/JLInF97/menu-compra-ha.git
Set-Location menu-compra-ha
git fetch origin --tags
git switch -c release/telegram-compra-1.3.0 v1.3.0b2
py -3.14 --version
py -3.14 tools/promote_beta.py prepare --beta-tag v1.3.0b2 --stable-version 1.3.0 --app-stable-version 1.1.2
if ($LASTEXITCODE -ne 0) { throw 'prepare falló; no ejecutar publish' }
```

Si ya tienes el clon, entra en él y empieza en `git fetch`; no ejecutes `git switch -c` otra vez sobre la rama ya creada. Revisa el único commit y su alcance:

```powershell
git status --short
git show --stat --oneline HEAD
git diff v1.3.0b2 HEAD -- menu_compra repository.yaml
```

**Detente y revisa ese diff antes de publicar**: sólo debe contener los cambios deterministas descritos; requirements/lock/Dockerfile y código funcional permanecen idénticos a la beta. El diff no debe estar vacío como en una promoción sólo de integración.

```powershell
py -3.14 tools/promote_beta.py publish --beta-tag v1.3.0b2 --stable-version 1.3.0 --app-stable-version 1.1.2
if ($LASTEXITCODE -ne 0) { throw 'Promoción no completada: conservar build/promotion-1.3.0.json' }
py -3.14 tools/promote_beta.py verify --beta-tag v1.3.0b2 --stable-version 1.3.0 --app-stable-version 1.1.2
```

`publish` espera por defecto hasta **5400 segundos**. Si hace falta más tiempo, repítelo o usa `--timeout 7200`; es un límite de espera, no un permiso para omitir CI.

**Con uv en PowerShell**, sustituye cada `py -3.14` anterior por `uv run --no-project --python 3.14 python`, por ejemplo:

```powershell
uv run --no-project --python 3.14 python tools/promote_beta.py prepare --beta-tag v1.3.0b2 --stable-version 1.3.0 --app-stable-version 1.1.2
if ($LASTEXITCODE -ne 0) { throw 'prepare falló; no ejecutar publish' }
# Revisar el commit y diff antes de publicar.
uv run --no-project --python 3.14 python tools/promote_beta.py publish --beta-tag v1.3.0b2 --stable-version 1.3.0 --app-stable-version 1.1.2
if ($LASTEXITCODE -ne 0) { throw 'Promoción incompleta: conservar el estado' }
uv run --no-project --python 3.14 python tools/promote_beta.py verify --beta-tag v1.3.0b2 --stable-version 1.3.0 --app-stable-version 1.1.2
```

## 3. Bash (Linux, macOS o Git Bash)

```bash
git clone https://github.com/JLInF97/menu-compra-ha.git
cd menu-compra-ha
git fetch origin --tags
git switch -c release/telegram-compra-1.3.0 v1.3.0b2
python3.14 --version
python3.14 tools/promote_beta.py prepare --beta-tag v1.3.0b2 --stable-version 1.3.0 --app-stable-version 1.1.2 &&
git show --stat --oneline HEAD &&
git diff v1.3.0b2 HEAD -- menu_compra repository.yaml
```

Revisa el diff **antes** de continuar:

```bash
python3.14 tools/promote_beta.py publish --beta-tag v1.3.0b2 --stable-version 1.3.0 --app-stable-version 1.1.2 &&
python3.14 tools/promote_beta.py verify --beta-tag v1.3.0b2 --stable-version 1.3.0 --app-stable-version 1.1.2
```

Con uv usa `uv run --no-project --python 3.14 python` en lugar de `python3.14`. En Git Bash también puedes usar `py -3.14` si tienes el lanzador Windows. No uses `pip` sin asociarlo al intérprete correcto.

## 4. Ensayar sin publicar ni subir una rama

Usa **otro clon limpio** y otra rama candidata. Se consulta la beta ya publicada en GitHub, pero no se crea ningún tag/release/rama remota y no se modifica main:

```bash
git fetch origin --tags
git switch -c ensayo/telegram-compra-1.3.0 v1.3.0b2
uv run --no-project --python 3.14 python tools/promote_beta.py prepare --beta-tag v1.3.0b2 --stable-version 1.3.0 --app-stable-version 1.1.2 --no-push
git show --stat --oneline HEAD
git diff v1.3.0b2 HEAD -- menu_compra repository.yaml
```

`prepare --no-push` **sí crea un commit local**, no es un dry-run que deje HEAD intacto. Si decides continuar con **ese mismo clon y estado**, repite `prepare` sin `--no-push` y con los mismos argumentos: verifica y sube el mismo SHA; no añade otro commit. Después ejecuta `publish`. No edites/amplíes el candidato: cualquier diferencia extra bloquea la publicación. El JSON informa `scope: app+integration`, `app_version: 1.1.2` y `requires_app_update: true`.

Para probar localmente con el entorno fijado (no es sustituto de la CI):

```bash
uv venv --python 3.14 .venv-promocion
uv pip sync --python .venv-promocion/Scripts/python.exe --require-hashes requirements-ci.lock
.venv-promocion/Scripts/python.exe -m pytest -q tests/test_promote_beta.py
```

En Linux/macOS usa `.venv-promocion/bin/python` en las dos últimas líneas; en PowerShell ejecuta `./.venv-promocion/Scripts/python.exe`. No sincronices ni alteres otro entorno compartido. Instalar paquetes de prueba **no es requisito del CLI**. Las pruebas usan repositorios Git temporales y un proveedor HTTP de prueba: **no publican en GitHub**.

## 5. Si se interrumpe o falla

1. No borres `build/promotion-1.3.0.json`, no hagas reset, rebase, amend, otro commit ni cambies el candidato; conserva el clon y vuelve a su rama original.
2. Si el primer `prepare` terminó, repítelo con los mismos tres argumentos de versión para comprobar/subir la misma rama si faltaba. Si el fallo ocurrió antes del commit/estado y dejó cambios locales, revísalos en un clon de ensayo; **no los descartes automáticamente**. Empieza en otro clon limpio si necesitas reconstruir.
3. Repite el mismo `publish`. Espera CI de nuevo y puede reanudar **su propio borrador**, conservar assets ya correctos y subir sólo los que falten. Un asset incorrecto/parcial, un borrador ajeno o una release pública ajena **bloquea**, no los borra ni los sobrescribe. Si expiraron artefactos, reejecuta **ambos workflows sobre la rama candidata exacta**, no sobre un tag u otro SHA; no cambies el código para maquillar el resultado.
4. Si Core ya se publicó y main quedó pendiente, el mismo `publish` sólo verifica la release pública/CI y completa el fast-forward, **sin reescribir esa release**. Si main/latest/históricos o Beta cambiaron de forma ajena desde `prepare`, detente y revisa la carrera; no hay force push ni rollback destructivo.
5. `verify` es de sólo lectura y devuelve éxito únicamente cuando tag, assets públicos, latest y main coinciden con la promoción completa. Si no está completa, devuelve error y debes reanudar con `publish`. Puedes consultar también la release y Actions desde el navegador.

No hay una transacción atómica entre GitHub Releases y refs de Git: una interrupción puede dejar un tag nuevo, un borrador o Core publicado con main aún pendiente. El estado permite reconocer lo propio, pero **perder el estado no autoriza adoptar o sobrescribir una release/tag existentes**. No crees el tag estable manualmente por adelantado. Si la protección de main impide su fast-forward por API, Core puede quedar publicado y main pendiente: revisa la política con el mantenedor, no desactives protecciones automáticamente.

## 6. Versiones futuras y actualización en HA

Para una futura beta de **integración solamente**, `menu_compra/` y `repository.yaml` deben ser idénticos a main: **omite `--app-stable-version` en los tres comandos**. El estado será `scope: integration`, `requires_app_update: false`; la app permanece idéntica a main y se verifica su instalador CI, pero se publican sólo componente, fuentes y SHA256SUMS, **sin duplicar el instalador histórico**. No puedes usar ese modo para ocultar un arreglo de app.

Para versiones futuras cambia tag, versión y rama, por ejemplo `v1.3.1b2` → `1.3.1`. La versión estable debe superar la integración de main y coincidir con la base del tag beta. Se aceptan tags `vX.Y.ZbN`, `vX.Y.Z-beta.N` y `vX.Y.Z-rc.N` sin ceros iniciales. Una app cambiada exige su propia beta coherente y objetivo estable explícito superior a main. **Nunca reutilices tags, nombres de instaladores históricos ni una release anterior.**

Si la prerelease ya lleva **`version: "1.3.0"`** en el manifiesto, también se admite: el canal beta se acredita por **tag prerelease publicado**, no sólo por el texto del manifiesto. `prepare` deja ese valor estable igual y modifica `documentation` si hace falta, guías/changelogs y, cuando corresponda, metadatos de app. Siempre crea un commit nuevo para CI de la promoción.

**Misma app estable 1.1.1 → 1.1.2:** copia Supervisor/HA + JSON → apagar Pre-release en Marketplace → seleccionar e instalar expresamente integración **1.3.0** → **reiniciar Core** → buscar actualizaciones en la tienda de apps y actualizar **la MISMA app normal a 1.1.2**, URL sin `#beta`. No desinstales ni cambies slug, `/data`, claves o ID de entrada. Verifica versión, datos y lectura/escritura del origen correcto; conserva entidad/chats/opciones de esa entrada. Apagar Pre-release no instala ni baja versiones por sí solo.

**App Beta 1.1.2b2 → app normal 1.1.2:** no es cambiar un interruptor de canal ni actualizar la misma identidad. Copia ambos lados; pausa Telegram/escritores y espera acciones. Primero integración estable 1.3.0 y reinicio; después instala/actualiza la app normal desde la URL **sin `#beta`**. Si quieres conservar cambios Beta, elige el origen y restaura en estable **una COPIA de su JSON: REEMPLAZA todo el destino, no mezcla**. Si ambas bases cambiaron hay que decidir qué conservar. Verifica primero datos y entrada estable; detén Beta, desactiva su autoarranque y **sólo su entrada** antes de reactivar Telegram estable. No confíes en deduplicación entre entradas. La rama y release Beta publicadas siguen intactas.

Esta herramienta no realiza pruebas físicas ni certifica Telegram real o el HA del usuario. La decisión de promover tras probar la beta es del mantenedor; las fixtures, Chromium y contenedores CI no sustituyen esa comprobación.
