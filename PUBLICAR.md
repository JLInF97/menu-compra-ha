# Publicar la integración beta como estable

Este procedimiento es **sólo para el mantenedor `JLInF97`**, después de probar la beta en su Home Assistant. No necesita Hermes ni scripts privados. El programa público `tools/promote_beta.py` sólo usa la biblioteca estándar y este repositorio.

## Qué publica y cuándo cambia main

- Ejemplo: integración **`v1.3.0b1` → `v1.3.0`**, versión del manifiesto **`1.3.0`**. La beta debe tener un tag y una **prerelease ya pública**.
- La **app estable permanece en 1.1.1** y no necesita actualización. No cambia `menu_compra/`, sus datos, versión, slug, identidad, protocolo ni instalador histórico. Tampoco se toca la rama Supervisor **`beta` / `#beta`**, sus tags, releases o assets.
- `prepare` crea **un commit nuevo en tu rama candidata**. Sólo cambia versión y `documentation` del manifiesto, las cabeceras de README/BETA/HA_TELEGRAM y una entrada nueva del changelog de la integración. Conserva el historial; no reemplaza versiones antiguas en bloque. El enlace `documentation` pasa de la rama beta a `blob/main/HA_TELEGRAM.md`.
- `prepare` normal sube **únicamente esa rama candidata**, nunca `main`. `prepare --no-push` ni siquiera escribe en GitHub: crea el commit y el estado locales y consulta GitHub en lectura.
- `publish` espera CI del **mismo SHA y la misma rama candidata**; no acepta resultados de main, un tag, otro commit o un PR. Exige los **cinco jobs de Pruebas** y **el job HACS**, con todos los controles. Descarga los artefactos Python 3.14, Core y ambos contenedores, comprueba JUnit/JSON, CRC, hashes y contenidos contra blobs Git. No hay `--skip-ci`, `--force` ni forma de publicar sólo con pruebas locales.
- Tras comprobarlo, crea **un tag nuevo**, una **release borrador propia**, sube y vuelve a descargar **sólo integración, fuentes y `SHA256SUMS`**. El instalador CI también se verifica, pero **no se duplica** en la nueva release estable.
- Primero publica la **integración Core** con `prerelease: false`, `make_latest: true` y comprueba bytes públicos. **Sólo entonces avanza `main` por fast-forward, `force: false`**. Desde ese momento Supervisor ve el mismo árbol de app que antes, sin una actualización nueva de la app. Hay un intervalo breve entre publicar Core y avanzar main; no interrumpas voluntariamente la operación.
- No se borran ni sustituyen assets o releases ya publicados. Antes y después comprueba tags históricos, rama Beta y bytes de assets históricos. Por eso puede tardar y consumir cuota de API/descarga. El estado sin credenciales se guarda en **`build/promotion-1.3.0.json`**, ignorado por Git. Consérvalo hasta finalizar.

## 1. Requisitos y autenticación

Instala **Git** y **Python 3.14**. Alternativa: instala **uv**, que selecciona Python 3.14 explícitamente; no dependas de qué `python` o `pip` venga primero en PATH. Para el CLI no necesitas instalar dependencias. Para ejecutar la suite local usa el lock con hashes como se indica más abajo.

En este PC Windows se puede reutilizar la sesión existente de **Git Credential Manager (GCM)**. El programa consulta GCM en memoria, verifica `/user` = `JLInF97` y el permiso `push` del repositorio, y usa un correo GitHub **noreply** en el commit. No cambia tu configuración global Git. Si necesitas iniciar sesión, hazlo **en la interfaz oficial de Git/GCM**, por ejemplo con `git credential-manager github login`, antes de preparar. No pegues contraseñas o tokens en conversaciones, argumentos de comandos, documentos o archivos del repositorio.

En otro sistema puedes usar GCM o una variable **`GH_TOKEN`** (`GITHUB_TOKEN` también se admite), suministrada por tu gestor de secretos/sesión. Debe pertenecer a `JLInF97`, tener acceso a **este repositorio**, lectura de **Actions**, y escritura de **Contents** (tags, releases y ramas). Un token clásico necesita `repo` o el alcance equivalente apropiado; el programa comprueba identidad y permisos efectivos y GitHub aplica sus scopes. No imprime ni guarda tokens y elimina Authorization al seguir redirecciones de descarga. Un fallo de permisos bloquea la operación; **no amplíes scopes ni desprotejas main a ciegas**.

El origin de lectura y escritura debe ser exactamente `JLInF97/menu-compra-ha`, por HTTPS o SSH canónico, sin credenciales incrustadas. Comprueba que estás en un **clon de trabajo limpio** y no en un directorio con cambios sin guardar. `main` debe seguir siendo el antecesor estable de la beta, con latest estable coherente; la app, `repository.yaml`, `hacs.json` y los dos workflows no pueden haber cambiado desde main. Si no se cumplen esos límites, este procedimiento de integración solamente no es aplicable: revisa la siguiente beta, sin saltarte las comprobaciones.

## 2. Windows PowerShell

Abre PowerShell en la carpeta donde quieres trabajar. Para un clon nuevo:

```powershell
git clone https://github.com/JLInF97/menu-compra-ha.git
Set-Location menu-compra-ha
git fetch origin --tags
git switch -c release/telegram-compra-1.3.0 v1.3.0b1
py -3.14 --version
py -3.14 tools/promote_beta.py prepare --beta-tag v1.3.0b1 --stable-version 1.3.0
if ($LASTEXITCODE -ne 0) { throw 'prepare falló; no ejecutar publish' }
```

Si ya tienes el clon, entra en él y empieza en `git fetch`; no ejecutes `git switch -c` otra vez sobre la rama ya creada. Revisa el único commit y su alcance:

```powershell
git status --short
git show --stat --oneline HEAD
git diff v1.3.0b1 HEAD -- menu_compra repository.yaml
py -3.14 tools/promote_beta.py publish --beta-tag v1.3.0b1 --stable-version 1.3.0
if ($LASTEXITCODE -ne 0) { throw 'Promoción no completada: conservar build/promotion-1.3.0.json' }
py -3.14 tools/promote_beta.py verify --beta-tag v1.3.0b1 --stable-version 1.3.0
```

El diff de la app y `repository.yaml` debe estar vacío. `publish` espera por defecto hasta **5400 segundos**. Si hace falta más tiempo, repítelo o usa `--timeout 7200`; es un límite de espera, no un permiso para omitir CI.

**Con uv en PowerShell**, sustituye cada `py -3.14` anterior por `uv run --python 3.14 python`, por ejemplo:

```powershell
uv run --python 3.14 python tools/promote_beta.py prepare --beta-tag v1.3.0b1 --stable-version 1.3.0
uv run --python 3.14 python tools/promote_beta.py publish --beta-tag v1.3.0b1 --stable-version 1.3.0
uv run --python 3.14 python tools/promote_beta.py verify --beta-tag v1.3.0b1 --stable-version 1.3.0
```

## 3. Bash (Linux, macOS o Git Bash)

```bash
git clone https://github.com/JLInF97/menu-compra-ha.git
cd menu-compra-ha
git fetch origin --tags
git switch -c release/telegram-compra-1.3.0 v1.3.0b1
python3.14 --version
python3.14 tools/promote_beta.py prepare --beta-tag v1.3.0b1 --stable-version 1.3.0 &&
git show --stat --oneline HEAD &&
git diff v1.3.0b1 HEAD -- menu_compra repository.yaml &&
python3.14 tools/promote_beta.py publish --beta-tag v1.3.0b1 --stable-version 1.3.0 &&
python3.14 tools/promote_beta.py verify --beta-tag v1.3.0b1 --stable-version 1.3.0
```

Con uv usa `uv run --python 3.14 python` en lugar de `python3.14`. En Git Bash también puedes usar `py -3.14` si tienes el lanzador Windows. No uses `pip` sin asociarlo al intérprete correcto.

## 4. Ensayar sin publicar ni subir una rama

Usa **otro clon limpio** y otra rama candidata. Se consulta la beta ya publicada en GitHub, pero no se crea ningún tag/release/rama remota y no se modifica main:

```bash
git fetch origin --tags
git switch -c ensayo/telegram-compra-1.3.0 v1.3.0b1
uv run --python 3.14 python tools/promote_beta.py prepare --beta-tag v1.3.0b1 --stable-version 1.3.0 --no-push
git show --stat --oneline HEAD
git diff v1.3.0b1 HEAD -- menu_compra repository.yaml
```

`prepare --no-push` **sí crea un commit local**, no es un dry-run que deje HEAD intacto. Si decides continuar con **ese mismo clon y estado**, repite `prepare` sin `--no-push`: verifica y sube el mismo SHA; no añade otro commit. Después ejecuta `publish`. No edites/amplíes el candidato: cualquier diferencia extra bloquea la publicación.

Para probar localmente con el entorno fijado (no es sustituto de la CI):

```bash
uv venv --python 3.14 .venv
uv pip sync --python .venv/Scripts/python.exe --require-hashes requirements-ci.lock
.venv/Scripts/python.exe -m pytest -q tests/test_promote_beta.py
```

En Linux/macOS usa `.venv/bin/python` en las dos últimas líneas. Estos comandos también funcionan en PowerShell para Windows. Las pruebas usan repositorios Git temporales y un proveedor HTTP de prueba: **no publican en GitHub**.

## 5. Si se interrumpe o falla

1. No borres `build/promotion-1.3.0.json`, no hagas reset, rebase, amend, otro commit ni cambies el candidato; conserva el clon y vuelve a su rama original.
2. Si el primer `prepare` terminó, repítelo para comprobar/subir la misma rama si faltaba. Si el fallo ocurrió antes del commit/estado y dejó cambios locales, revísalos en un clon de ensayo; **no los descartes automáticamente**. Empieza en otro clon limpio si necesitas reconstruir.
3. Repite el mismo `publish`. Espera CI de nuevo y puede reanudar **su propio borrador**, conservar assets ya correctos y subir sólo los que falten. Un asset incorrecto/parcial, un borrador ajeno o una release pública ajena **bloquea**, no los borra ni los sobrescribe. Si expiraron artefactos, reejecuta **ambos workflows sobre la rama candidata exacta**, no sobre un tag u otro SHA; no cambies el código para maquillar el resultado.
4. Si Core ya se publicó y main quedó pendiente, el mismo `publish` sólo verifica la release pública/CI y completa el fast-forward, **sin reescribir esa release**. Si main/latest/históricos o Beta cambiaron de forma ajena desde `prepare`, detente y revisa la carrera; no hay force push ni rollback destructivo.
5. `verify` es de sólo lectura y devuelve éxito únicamente cuando tag, assets públicos, latest y main coinciden con la promoción completa. Si no está completa, devuelve error y debes reanudar con `publish`. Puedes consultar también la release y Actions desde el navegador.

No hay una transacción atómica entre GitHub Releases y refs de Git: una interrupción puede dejar un tag nuevo, un borrador o Core publicado con main aún pendiente. El estado permite reconocer lo propio, pero **perder el estado no autoriza adoptar o sobrescribir una release/tag existentes**. No crees el tag estable manualmente por adelantado. Si la protección de main impide su fast-forward por API, Core puede quedar publicado y main pendiente: revisa la política con el mantenedor, no desactives protecciones automáticamente.

## 6. Versiones futuras y actualización en HA

Para una futura beta de **integración solamente**, cambia ambos argumentos y el nombre de rama, por ejemplo `v1.3.1b2` → `1.3.1` y `release/telegram-compra-1.3.1`. La versión estable debe ser superior a la integración de main y coincidir con la base del tag beta. Se aceptan tags `vX.Y.ZbN`, `vX.Y.Z-beta.N` y `vX.Y.Z-rc.N` (sin ceros iniciales). **No renombres ni reutilices tags históricos.**

Si la prerelease ya lleva **`version: "1.3.0"`** en el manifiesto, también se admite: el canal beta se acredita por **tag prerelease publicado**, no sólo por el texto del manifiesto. `prepare` deja ese valor estable igual y sólo modifica `documentation` si hace falta, cabeceras y la nueva entrada del changelog. Sigue creando un commit nuevo para CI de la promoción y no exige actualizar la app.

En Home Assistant, después de la publicación: copia de seguridad → Marketplace, apagar Pre-release y **seleccionar/instalar explícitamente 1.3.0** → **reiniciar Core** → comprobar versión y una lectura/escritura en la entrada correcta. **No hay que actualizar/reinstalar la app 1.1.1 ni instalar la app Beta.** Apagar Pre-release no instala ni baja versiones por sí solo. Un único dominio de integración atiende las entradas autorizadas; no asignes los mismos chats activos a dos instalaciones.

Esta herramienta no realiza pruebas físicas ni certifica Telegram real o el HA del usuario. La decisión de promover tras probar la beta es del mantenedor; las fixtures, Chromium y contenedores CI no sustituyen esa comprobación.
