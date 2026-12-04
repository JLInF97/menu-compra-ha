"""Promoción de integración beta a estable. Sólo stdlib; nunca publica sin CI.

prepare crea un commit candidato y (salvo --no-push) sube SU rama.
publish espera la CI de ese SHA/ref, publica Core y sólo después avanza main.
verify es de sólo lectura. Véase PUBLICAR.md. No actualiza la app ni #beta.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from typing import Any
import uuid

ROOT = Path(__file__).resolve().parents[1]
REPO = "JLInF97/menu-compra-ha"
OWNER = "JLInF97"
API_ROOT = "https://api.github.com"
PREFIX = "/repos/" + REPO
MANIFEST = "custom_components/menu_compra/manifest.json"
CHANGELOG = "custom_components/menu_compra/CHANGELOG.md"
DOCS = ("README.md", "BETA.md", "HA_TELEGRAM.md")
ALLOWED = {MANIFEST, CHANGELOG, *DOCS}
JOB_NAMES = {
    "ci.yml": {"Python 3.12 · Chromium · paquetes", "Python 3.14 · Chromium · paquetes",
               "Telegram nativo · Core 2026.11.1 real aislado",
               "Contenedor Linux amd64 · producción", "Contenedor Linux arm64 · producción"},
    "hacs.yml": {"Integración personalizada · HACS oficial"},
}
CORE_CHECKS = {
    "setup-registers-native-listener-without-automation-or-replay",
    "first-fresh-command-from-unknown-state-and-real-core-roundtrip",
    "legacy-and-native-share-deduplication",
    "unauthorized-chat-and-unrelated-entity-have-no-effects",
    "unload-removes-listener-task-and-services",
    "reload-has-one-listener-and-does-not-replay-current-state",
    "cleared-options-disable-native-telegram",
    "multiple-origins-credentials-services-and-telegram-chats-remain-scoped",
    "native-shopping-renders-all-rows-with-compact-quantities-without-pagination",
    "native-third-row-button-targets-snapshot-id-not-visible-position-as-id",
    "native-comma-buy-command-dispatches-each-product-once-to-correct-origin",
    "unloading-beta-keeps-stable-runtime-listener-and-services-alive",
}


class Stop(RuntimeError):
    """Error público deliberadamente sin respuestas/credenciales del proveedor."""


def require(condition, message):
    if not condition:
        raise Stop(message)


def git(root, *args, env=None, binary=False, input_data=None) -> Any:
    result = subprocess.run(["git", "-C", str(root), *args], input=input_data,
                            capture_output=True, env=env, timeout=180)
    require(result.returncode == 0, "Git falló: " + args[0] + ". No se muestra su salida por seguridad.")
    return result.stdout if binary else result.stdout.decode("utf-8").strip()


def clean(root):
    require(not git(root, "status", "--porcelain", "--untracked-files=all"),
            "El árbol debe estar limpio (incluidos archivos nuevos); build/ queda ignorado.")
    require(git(root, "check-ignore", "build/promotion-state.json") == "build/promotion-state.json",
            "build/ debe estar ignorado por Git.")


def origin(root):
    allowed = {f"https://github.com/{REPO}.git", f"https://github.com/{REPO}",
               f"git@github.com:{REPO}.git", f"ssh://git@github.com/{REPO}.git"}
    for flags in (("--all",), ("--push", "--all")):
        urls = git(root, "remote", "get-url", *flags, "origin").splitlines()
        require(len(urls) == 1 and urls[0] in allowed, "origin debe apuntar exactamente a " + REPO)
    require(git(root, "rev-parse", "--show-toplevel").replace("\\", "/").casefold() ==
            str(root.resolve()).replace("\\", "/").casefold(), "Ejecuta desde la raíz de este repositorio.")


def versions(beta, stable):
    # Tags de HA (PEP 440) y SemVer prerelease; no normalizar entradas inválidas.
    number = r"(?:0|[1-9][0-9]*)"
    core = rf"{number}\.{number}\.{number}"
    require(re.fullmatch(core, stable) is not None, "--stable-version debe ser X.Y.Z, sin v ni prerelease.")
    match = re.fullmatch(rf"v({core})(?:b[1-9][0-9]*|-(?:beta|rc)\.[1-9][0-9]*)", beta)
    require(match is not None and match[1] == stable,
            "--beta-tag debe ser vX.Y.ZbN, vX.Y.Z-beta.N o vX.Y.Z-rc.N del mismo X.Y.Z.")
    return beta[1:]


def blob_id(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def digest(data):
    return hashlib.sha256(data).hexdigest()


class NoCredentialRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        require(urllib.parse.urlsplit(newurl).scheme == "https", "Redirección no HTTPS bloqueada.")
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if redirected is not None:
            # Nunca enviar bearer a Azure/S3 ni a ninguna redirección.
            for key in list(redirected.headers):
                if key.lower() == "authorization":
                    del redirected.headers[key]
        return redirected


class GitHub:
    def __init__(self, token=None):
        self.token = token
        self.opener = urllib.request.build_opener(NoCredentialRedirect())

    def request(self, method, path, body=None, raw=False, asset=False, missing=False) -> Any:
        url = API_ROOT + path if path.startswith("/") else path
        parsed = urllib.parse.urlsplit(url)
        require(parsed.scheme == "https" and parsed.hostname in {"api.github.com", "uploads.github.com"},
                "Destino de API no permitido.")
        headers = {"Accept": "application/octet-stream" if asset else "application/vnd.github+json",
                   "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "menu-compra-promote-beta"}
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        if isinstance(body, bytes):
            headers["Content-Type"] = "application/octet-stream"
            data = body
        elif body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body).encode("utf-8")
        else:
            data = None
        try:
            with self.opener.open(urllib.request.Request(url, data=data, headers=headers, method=method), timeout=90) as response:
                payload = response.read()
        except urllib.error.HTTPError as error:
            if missing and error.code == 404:
                return None
            raise Stop(f"GitHub HTTP {error.code} ({method}); no se ha omitido ningún control.") from None
        except (OSError, urllib.error.URLError):
            raise Stop("No se pudo completar la conexión con GitHub; puedes volver a intentar.") from None
        return payload if raw else json.loads(payload) if payload else None

    def get(self, path, **kwargs):
        return self.request("GET", path, **kwargs)

    def pages(self, path, key=None):
        result = []
        page = 1
        while True:
            payload = self.get(path + ("&" if "?" in path else "?") + f"per_page=100&page={page}")
            rows = payload[key] if key else payload
            result.extend(rows)
            if len(rows) < 100:
                if key and "total_count" in payload:
                    require(len(result) == payload["total_count"], "Paginación incompleta de GitHub.")
                return result
            page += 1

    def identity(self):
        user = self.get("/user")
        repository = self.get(PREFIX)
        require(user.get("login") == OWNER and isinstance(user.get("id"), int),
                "La identidad GitHub autenticada debe ser " + OWNER)
        require(repository.get("full_name") == REPO and repository.get("permissions", {}).get("push") is True,
                "La credencial necesita escritura Contents en este repositorio.")
        return user


def authenticate(root):
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")
        result = subprocess.run(["git", "-C", str(root), "-c", "credential.helper=", "-c",
                                 "credential.helper=manager", "credential", "fill"],
                                input="protocol=https\nhost=github.com\nusername=" + OWNER + "\n\n",
                                capture_output=True, text=True, env=env, timeout=45)
        require(result.returncode == 0, "No hay autenticación GCM utilizable. Inicia sesión en GitHub con GCM o usa GH_TOKEN.")
        values = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
        token = values.get("password")
    require(bool(token), "Falta autenticación GitHub. Nunca pegues claves en un chat.")
    api = GitHub(token)
    return api, api.identity()


def commit_sha(api, tag):
    obj = api.get(PREFIX + "/git/ref/tags/" + urllib.parse.quote(tag, safe=""))["object"]
    for _ in range(8):
        if obj["type"] == "commit":
            return obj["sha"]
        require(obj["type"] == "tag", "El tag no identifica un commit.")
        obj = api.get(PREFIX + "/git/tags/" + obj["sha"])["object"]
    raise Stop("Demasiados tags anotados anidados.")


def readonly_api(root):
    # Reutilizar GCM también para la cuota de lectura, sin convertirlo en requisito de --no-push.
    try:
        api, _ = authenticate(root)
        return api
    except (Stop, OSError, subprocess.SubprocessError):
        return GitHub()


def ref_sha(api, branch):
    return api.get(PREFIX + "/git/ref/heads/" + urllib.parse.quote(branch, safe=""))["object"]["sha"]


def release_record(api, release):
    assets = api.pages(PREFIX + f"/releases/{release['id']}/assets")
    return {"id": release["id"], "tag_name": release["tag_name"], "draft": release["draft"],
            "prerelease": release["prerelease"], "target_commitish": release["target_commitish"],
            "name": release["name"], "body": release.get("body"),
            "assets": [{"id": asset["id"], "name": asset["name"], "size": asset["size"],
                        "sha256": digest(api.get(PREFIX + f"/releases/assets/{asset['id']}", raw=True, asset=True))}
                       for asset in sorted(assets, key=lambda a: a["id"])]}


def snapshot(api, exclude_tag=None):
    refs = api.pages(PREFIX + "/git/matching-refs/tags/")
    # main se controla por separado: puede avanzar sólo al final de publish.
    beta = api.get(PREFIX + "/git/ref/heads/beta", missing=True)
    releases = api.pages(PREFIX + "/releases")
    return {"tags": {row["ref"]: row["object"]["sha"] for row in refs
                     if row["ref"] != "refs/tags/" + str(exclude_tag)},
            "beta": beta["object"]["sha"] if beta else None,
            "releases": [release_record(api, row) for row in sorted(releases, key=lambda r: r["id"])
                         if row["tag_name"] != exclude_tag]}


def state_path(root, stable):
    return root / "build" / f"promotion-{stable}.json"


def save(root, state):
    path = state_path(root, state["stable_version"])
    path.parent.mkdir(parents=True, exist_ok=True)
    require(not path.is_symlink() and path.parent.resolve() == root.resolve() / "build", "Estado fuera de build/ bloqueado.")
    temp = path.with_suffix(".json.tmp")
    require(not temp.is_symlink(), "Archivo temporal de estado enlazado: bloqueado.")
    temp.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def read_state(root, beta, stable):
    path = state_path(root, stable)
    require(path.is_file() and not path.is_symlink(), "No hay estado local: ejecuta prepare en este clon primero.")
    state = json.loads(path.read_text(encoding="utf-8"))
    require(state.get("schema") == 1 and state.get("repo") == REPO and
            state.get("beta_tag") == beta and state.get("stable_version") == stable,
            "El estado no corresponde a esta promoción.")
    return state


def tree(root, ref, prefix=""):
    raw = git(root, "ls-tree", "-rz", "--full-tree", ref, "--", prefix or ".", binary=True)
    result = {}
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        metadata, name = entry.split(b"\t", 1)
        mode, kind, sha = metadata.decode().split()
        require(kind == "blob" and mode in {"100644", "100755"}, "Symlink/submódulo no permitido en paquetes.")
        result[name.decode("utf-8")] = sha
    return result


def read_at(root, ref, name):
    return git(root, "show", f"{ref}:{name}", binary=True)


def planned_changes(root, beta_sha, beta_version, stable, main_sha):
    old = read_at(root, beta_sha, MANIFEST)
    manifest = json.loads(old)
    require(manifest.get("domain") == "menu_compra" and manifest.get("version") in {beta_version, stable},
            "Versión/dominio de la beta incompatible con esta promoción.")
    documentation = manifest.get("documentation", "")
    require(documentation.startswith(f"https://github.com/{REPO}/blob/") and documentation.endswith("/HA_TELEGRAM.md"),
            "documentation del manifiesto no pertenece a este repositorio.")
    # Editar sólo los dos valores; no reserializar el manifiesto entero.
    text = old.decode("utf-8")
    for key, value in (("version", stable), ("documentation", f"https://github.com/{REPO}/blob/main/HA_TELEGRAM.md")):
        text, count = re.subn(r'("' + key + r'"\s*:\s*)"[^"\n]*"', lambda m: m[1] + json.dumps(value), text)
        require(count == 1, "Campo del manifiesto duplicado/ausente: " + key)
    changes = {MANIFEST: text.encode("utf-8")}
    banner = (f"**Promoción estable de la integración {stable} (desde `{beta_version}`).** "
              "La app estable no cambia ni necesita actualización. En Marketplace apaga Pre-release, "
              f"selecciona expresamente **{stable}**, instala y reinicia **Core**. "
              "El interruptor no cambia por sí solo la versión instalada. [Publicación reproducible](PUBLICAR.md).\n")
    old_version = json.loads(read_at(root, main_sha, MANIFEST))["version"]
    for name in DOCS:
        original = read_at(root, beta_sha, name).decode("utf-8")
        heading, separator, rest = original.partition("\n")
        # Mantener literalmente las instrucciones beta como archivo, no convertir su historia en estable.
        if name == "BETA.md":
            heading = f"# Beta archivada · integración {beta_version} · estable {stable}"
            rest = ("\nLas instrucciones beta siguientes quedan archivadas; para la estable usa el aviso superior.\n\n"
                    "<details>\n<summary>Guía beta original (histórica)</summary>\n" + rest + "\n</details>\n")
        else:
            # Sustituir sólo el párrafo vivo de estado, nunca el resto del historial.
            paragraphs = rest.lstrip("\n").split("\n\n", 1)
            intro = (f"**Integración estable {stable} · app normal estable sin cambios.** "
                     "Compra Telegram compacta y lotes por comas; no hay migración ni actualización de app.\n\n")
            rest = intro + (paragraphs[1] if len(paragraphs) == 2 else "")
            if name == "README.md":
                start = rest.find("## Probar la beta solo de integración\n")
                end = rest.find("## Versión estable: dos piezas\n")
                if start >= 0 and end > start:
                    rest = (rest[:start] + "<details>\n<summary>Prueba original de la beta (histórica)</summary>\n\n" +
                            rest[start:end] + "</details>\n\n" + rest[end:])
                # Sólo la fila de versión ACTUAL; otras versiones numéricas son historia.
                rest = re.sub(r"(\| \*\*Integración Menú y Compra\*\* \| \*\*)[^*]+(\*\* \|)",
                              lambda m: m[1] + stable + m[2], rest)
                start = rest.find("## Empezar en estable: instalación nueva\n")
                end = rest.find("**¿Ya lo usabas?**", start) if start >= 0 else -1
                if start >= 0 and end > start:
                    # Bloque de instalación viva delimitado; no tocar transición/historia inferior.
                    section = rest[start:end].replace("integración " + old_version, "integración " + stable)
                    rest = rest[:start] + section + rest[end:]
            else:
                start = rest.find("## 1. Instalar o actualizar solo la integración beta\n")
                end = rest.find("### Instalación estable y transición histórica de la app\n")
                if start >= 0 and end > start:
                    rest = (rest[:start] + f"## 1. Instalar o actualizar la integración estable {stable}\n\n" +
                            "Copia Supervisor/HA + exportación JSON → apagar Pre-release en Marketplace → " +
                            f"seleccionar e instalar expresamente **{stable}** → **reiniciar Core**. " +
                            "La app normal continúa intacta, sin reinstalarla ni actualizarla; conserva entrada y opciones. " +
                            "No uses otra app ni el repositorio #beta. Apagar Pre-release no instala otra versión por sí solo.\n\n" +
                            rest[end:])
        changes[name] = (heading + separator + "\n" + banner + "\n" + rest).encode("utf-8")
    original = read_at(root, beta_sha, CHANGELOG).decode("utf-8")
    first, separator, rest = original.partition("\n")
    entry = (f"\n## {stable} · estable\n\n- Promoción de `{beta_version}`: mismo código funcional de integración, "
             "sólo versión, enlace de documentación y cabeceras de publicación.\n"
             "- No actualiza la app estable ni la app Beta de Supervisor; datos y protocolo intactos.\n"
             "- Instalar la integración estable y reiniciar Core. No requiere actualizar la app.\n")
    changes[CHANGELOG] = (first + separator + entry + rest).encode("utf-8")
    return {name: data for name, data in changes.items() if data != read_at(root, beta_sha, name)}


def verify_candidate(root, state):
    clean(root)
    origin(root)
    require(git(root, "branch", "--show-current") == state["branch"] and
            state["branch"] not in {"main", "beta", ""}, "Cambia a la rama candidata original.")
    require(git(root, "rev-parse", "HEAD") == state["candidate_sha"], "HEAD no es el candidato exacto; no se publica otro SHA.")
    parents = git(root, "rev-list", "--parents", "-n", "1", "HEAD").split()
    require(parents == [state["candidate_sha"], state["beta_sha"]], "El candidato no es un único commit sobre el tag beta.")
    expected = planned_changes(root, state["beta_sha"], state["beta_tag"][1:], state["stable_version"], state["main_old_sha"])
    changed = set(git(root, "diff", "--name-only", state["beta_sha"], "HEAD").splitlines())
    require(changed == set(expected) and changed <= ALLOWED, "El candidato contiene cambios no autorizados.")
    for name, data in expected.items():
        require(read_at(root, "HEAD", name) == data, "Cambio no autorizado en " + name)
    require(tree(root, "HEAD", "menu_compra") == tree(root, state["main_old_sha"], "menu_compra"),
            "La app difiere de main estable; este CLI sólo admite integración.")


def remote_guards(api, state, allow_main=False):
    require(commit_sha(api, state["beta_tag"]) == state["beta_sha"], "El tag beta cambió.")
    require(snapshot(api, state["stable_tag"]) == state["protected"], "Cambió un histórico, asset o rama/tag Beta: bloqueado.")
    require(ref_sha(api, "main") in ({state["main_old_sha"], state["candidate_sha"]} if allow_main else {state["main_old_sha"]}),
            "main avanzó desde prepare. No se hace force push; prepara otra promoción tras revisar.")
    latest = api.get(PREFIX + "/releases/latest")
    allowed = {state["latest_id"]}
    if allow_main and state.get("release_id"):
        allowed.add(state["release_id"])
    require(latest["id"] in allowed, "latest cambió desde prepare.")


def push_candidate(root, api, state):
    api.identity()
    branch = state["branch"]
    remote = api.get(PREFIX + "/git/ref/heads/" + urllib.parse.quote(branch, safe=""), missing=True)
    require(remote is None or remote["object"]["sha"] == state["candidate_sha"], "La rama remota ya tiene otro SHA.")
    if remote is None:
        require(api.token is not None, "Se necesita autenticación para subir el candidato.")
        encoded = base64.b64encode(("x-access-token:" + api.token).encode()).decode("ascii")
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never", GIT_CONFIG_COUNT="2",
                   GIT_CONFIG_KEY_0="http.https://github.com/.extraheader",
                   GIT_CONFIG_VALUE_0="AUTHORIZATION: basic " + encoded,
                   GIT_CONFIG_KEY_1="credential.helper", GIT_CONFIG_VALUE_1="")
        # Usar HTTPS canónico también con un origin SSH; sin tokens en argv o configuración persistente.
        git(root, "push", f"https://github.com/{REPO}.git", f"HEAD:refs/heads/{branch}", env=env)
    require(ref_sha(api, branch) == state["candidate_sha"], "La lectura remota no confirma el candidato subido.")
    state["pushed"] = True
    save(root, state)


def prepare(root, args, api=None, user=None):
    beta_version = versions(args.beta_tag, args.stable_version)
    origin(root)
    clean(root)
    if api is None:
        api, user = (readonly_api(root), None) if args.no_push else authenticate(root)
    path = state_path(root, args.stable_version)
    if path.exists():
        state = read_state(root, args.beta_tag, args.stable_version)
        verify_candidate(root, state)
        remote_guards(api, state)
        if not args.no_push:
            push_candidate(root, api, state)
        return state
    branch = git(root, "branch", "--show-current")
    require(branch not in {"main", "beta", ""}, "prepare necesita una rama nueva (no main, beta ni detached HEAD).")
    require(git(root, "check-ref-format", "--branch", branch) == branch, "Nombre de rama inválido.")
    beta_sha = git(root, "rev-parse", args.beta_tag + "^{commit}")
    require(git(root, "rev-parse", "HEAD") == beta_sha, "HEAD debe coincidir exactamente con --beta-tag.")
    release = api.get(PREFIX + "/releases/tags/" + urllib.parse.quote(args.beta_tag, safe=""))
    require(release["tag_name"] == args.beta_tag and release.get("prerelease") is True and not release.get("draft"),
            "El tag beta necesita una prerelease pública; no se promociona una release estable ni borrador.")
    require(commit_sha(api, args.beta_tag) == beta_sha, "El tag beta local no coincide con GitHub.")
    main_sha = ref_sha(api, "main")
    git(root, "fetch", "--no-tags", "origin", "main")
    require(git(root, "rev-parse", "FETCH_HEAD") == main_sha, "main cambió durante fetch.")
    require(git(root, "merge-base", beta_sha, main_sha) == main_sha, "La beta no desciende del main estable actual.")
    main_manifest = json.loads(read_at(root, main_sha, MANIFEST))
    beta_manifest = json.loads(read_at(root, beta_sha, MANIFEST))
    require({k: v for k, v in beta_manifest.items() if k not in {"version", "documentation"}} ==
            {k: v for k, v in main_manifest.items() if k not in {"version", "documentation"}},
            "La beta cambia metadatos de integración fuera de versión/documentation; revisión manual necesaria.")
    old_version = main_manifest["version"]
    require(re.fullmatch(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)", old_version) is not None and
            tuple(map(int, old_version.split("."))) < tuple(map(int, args.stable_version.split("."))),
            "La versión estable debe superar la versión actual de main.")
    require(tree(root, beta_sha, "menu_compra") == tree(root, main_sha, "menu_compra"),
            "La beta cambia la app: este CLI es exclusivamente para la integración.")
    for metadata in ("repository.yaml", "hacs.json", ".github/workflows/ci.yml", ".github/workflows/hacs.yml"):
        require(read_at(root, beta_sha, metadata) == read_at(root, main_sha, metadata),
                metadata + " cambia la distribución/CI estable: revisión manual necesaria, no se omiten controles.")
    stable_tag = "v" + args.stable_version
    require(api.get(PREFIX + "/git/ref/tags/" + stable_tag, missing=True) is None and
            api.get(PREFIX + "/releases/tags/" + stable_tag, missing=True) is None,
            "La versión estable ya tiene tag o release. No se sobrescribe.")
    latest = api.get(PREFIX + "/releases/latest")
    require(not latest["prerelease"] and not latest["draft"] and latest["tag_name"] == "v" + old_version,
            "latest y la versión estable de main no coinciden.")
    protected = snapshot(api)
    published_beta = next((r for r in protected["releases"] if r["id"] == release["id"]), None)
    require(published_beta is not None, "No se pudo conservar la evidencia de la beta pública.")
    changes = planned_changes(root, beta_sha, beta_version, args.stable_version, main_sha)
    # Validar todo antes de la primera escritura.
    if not args.no_push:
        require(user is not None, "Falta identidad autenticada.")
    name = user["login"] if user else OWNER
    email = f"{user['id']}+{name}@users.noreply.github.com" if user else f"{OWNER}@users.noreply.github.com"
    for relative, data in changes.items():
        (root / relative).write_bytes(data)
    git(root, "add", "--", *sorted(changes))
    git(root, "-c", "user.name=" + name, "-c", "user.email=" + email, "-c", "commit.gpgsign=false",
        "commit", "-m", f"Promote integration {args.beta_tag} to {stable_tag}")
    state = {"schema": 1, "repo": REPO, "beta_tag": args.beta_tag, "beta_sha": beta_sha,
             "stable_version": args.stable_version, "stable_tag": stable_tag, "branch": branch,
             "main_old_sha": main_sha, "latest_id": latest["id"], "protected": protected,
             "published_beta_digest": digest(json.dumps(published_beta, sort_keys=True).encode("utf-8")),
             "candidate_sha": git(root, "rev-parse", "HEAD"), "pushed": False,
             "promotion_id": uuid.uuid4().hex}
    save(root, state)
    verify_candidate(root, state)
    remote_guards(api, state)
    if not args.no_push:
        push_candidate(root, api, state)
    return state


def validate_jobs(jobs, workflow):
    require(len(jobs) == len(JOB_NAMES[workflow]) and {j["name"] for j in jobs} == JOB_NAMES[workflow],
            f"{workflow}: no están todos los jobs esperados (sin jobs ignorados).")
    for job in jobs:
        require(job.get("status") == "completed" and job.get("conclusion") == "success", "Un job no terminó correctamente.")
        require(bool(job.get("steps")), "Job sin pasos verificables.")
        for step in job["steps"]:
            # El único skip legítimo del YAML: QEMU no aplica a amd64.
            qemu_skip = (job["name"] == "Contenedor Linux amd64 · producción" and
                         step["name"] == "Emular arm64 únicamente cuando es necesario" and step.get("conclusion") == "skipped")
            require(step.get("status") == "completed" and (step.get("conclusion") == "success" or qemu_skip),
                    "Paso de CI fallido/omitido: " + step["name"])


def wait_ci(api, state, seconds):
    deadline = time.monotonic() + seconds
    while True:
        selected = {}
        pending = False
        for workflow in JOB_NAMES:
            query = urllib.parse.urlencode({"head_sha": state["candidate_sha"], "branch": state["branch"], "event": "push"})
            runs = api.pages(PREFIX + f"/actions/workflows/{workflow}/runs?" + query, "workflow_runs")
            runs = [r for r in runs if r["head_sha"] == state["candidate_sha"] and
                    r["head_branch"] == state["branch"] and r.get("event") == "push" and
                    r.get("path") == ".github/workflows/" + workflow]
            if not runs:
                pending = True
                continue
            run = max(runs, key=lambda r: r["id"])
            if run["status"] != "completed":
                pending = True
                continue
            require(run.get("conclusion") == "success", f"{workflow} falló: corrige el fallo; no se omite CI.")
            attempt = run.get("run_attempt", 1)
            jobs = api.pages(PREFIX + f"/actions/runs/{run['id']}/attempts/{attempt}/jobs", "jobs")
            validate_jobs(jobs, workflow)
            selected[workflow] = {"id": run["id"], "attempt": attempt}
        if not pending and len(selected) == 2:
            return selected
        require(time.monotonic() < deadline, "Tiempo de espera CI agotado; reintenta publish. No se publicó la estable.")
        time.sleep(min(20, max(0, deadline - time.monotonic())))


def unzip(data):
    result = {}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        require(archive.testzip() is None, "ZIP con CRC incorrecto.")
        for info in archive.infolist():
            name = info.filename
            original = info.orig_filename  # zipfile normaliza separadores al leer en Windows.
            path = PurePosixPath(name)
            require(not path.is_absolute() and ".." not in path.parts and ":" not in name and "\\" not in original,
                    "ZIP con ruta insegura.")
            if info.is_dir():
                continue
            require(name not in result and info.file_size < 200_000_000 and
                    ((info.external_attr >> 16) & 0o170000) != 0o120000, "ZIP con duplicados, symlink o tamaño inesperado.")
            result[name] = archive.read(info)
    require(bool(result), "ZIP vacío.")
    return result


def junit(data):
    require(b"<!DOCTYPE" not in data and b"<!ENTITY" not in data, "XML JUnit inseguro.")
    element = ET.fromstring(data)
    cases = element.findall(".//testcase")
    require(bool(cases), "JUnit sin pruebas.")
    require(not element.findall(".//failure") and not element.findall(".//error") and not element.findall(".//skipped"),
            "JUnit contiene fallos o pruebas omitidas.")
    suites = [element] if element.tag == "testsuite" else element.findall("./testsuite")
    require(bool(suites) and sum(int(s.get("tests", "0")) for s in suites) == len(cases), "Recuento JUnit inconsistente.")
    for suite in suites:
        require(all(int(suite.get(key, "0")) == 0 for key in ("failures", "errors", "skipped")), "JUnit no limpio.")
    return len(cases)


def one_suffix(files, suffix):
    matches = [data for name, data in files.items() if name == suffix or name.endswith("/" + suffix)]
    require(len(matches) == 1, "Artefacto: falta o está duplicado " + suffix)
    return matches[0]


def browser_reports(files):
    for directory in ("browser-evidence", "ci-release-evidence"):
        for scenario, filename, key in (("regresion", "navegador.json", "success"),
                                        ("conexion-ha", "conexion-ha.json", "passed"),
                                        ("branding", "branding.json", "success"),
                                        ("enlace-automatico", "enlace-automatico.json", "passed")):
            report = json.loads(one_suffix(files, f"{directory}/{scenario}/{filename}"))
            require(report.get(key) is True and bool(report.get("cases")) and
                    not any(report.get(k) for k in ("errors", "failedResponses", "pageErrors")),
                    "Prueba Chromium incompleta/fallida.")


def check_zip_content(data, expected, git_tree, prefix=""):
    files = unzip(data)
    require(set(files) == {prefix + name for name in expected}, "Conjunto de archivos ZIP distinto al código candidato.")
    for name in expected:
        require(blob_id(files[prefix + name]) == git_tree[name], "ZIP no coincide con blob Git: " + name)
    return files


def collect_payload(root, api, state, runs):
    artifacts = api.pages(PREFIX + f"/actions/runs/{runs['ci.yml']['id']}/artifacts", "artifacts")
    required_names = {"pruebas-python-3.14", "telegram-core-2026.11.1", "contenedor-amd64", "contenedor-arm64"}
    downloaded = {}
    for name in required_names:
        rows = [a for a in artifacts if a["name"] == name and not a.get("expired")]
        require(len(rows) == 1, "Falta o está duplicado el artefacto " + name)
        artifact = rows[0]
        run = artifact.get("workflow_run", {})
        require(run.get("id") == runs["ci.yml"]["id"] and run.get("head_sha") == state["candidate_sha"] and
                run.get("head_branch") == state["branch"], "Artefacto de otro SHA/ref/run.")
        raw = api.get(PREFIX + f"/actions/artifacts/{artifact['id']}/zip", raw=True)
        if artifact.get("digest"):
            require(artifact["digest"] == "sha256:" + digest(raw), "Digest del artefacto CI incorrecto.")
        downloaded[name] = unzip(raw)
    py = downloaded["pruebas-python-3.14"]
    counts = {name: junit(one_suffix(py, name)) for name in (
        "test-evidence/pytest.xml", "ci-release-evidence/pytest-extracted.xml",
        "ci-release-evidence/pytest-integration-extracted.xml")}
    require(counts["test-evidence/pytest.xml"] == counts["ci-release-evidence/pytest-extracted.xml"],
            "Las suites fuente y extraída no tienen el mismo recuento.")
    browser_reports(py)
    core = json.loads(one_suffix(downloaded["telegram-core-2026.11.1"], "telegram-native.json"))
    require(core.get("success") is True and core.get("core_version") == "2026.11.1" and
            core.get("real_core_helpers_and_registries") is True and bool(core.get("checks")) and
            core.get("http_shopping_and_writes_fixture") is True and CORE_CHECKS <= set(core["checks"]) and
            core.get("check_count") == len(core["checks"]) and len(set(core["checks"])) == core["check_count"],
            "Evidencia Core incompleta/fallida.")
    for arch in ("amd64", "arm64"):
        report = json.loads(one_suffix(downloaded["contenedor-" + arch], f"container-{arch}.json"))
        require(report.get("status") == "passed" and report.get("platform") == "linux/" + arch and
                report.get("image_platform") == "linux/" + arch and report.get("published_ports") is False and
                report.get("cleanup_errors") == [] and report.get("persistence", {}).get("volume_probe") == "ok",
                "Evidencia de contenedor incompleta/fallida.")
        for key in ("before_restart", "after_restart"):
            probe = report.get(key, {})
            require(probe.get("bridge_disabled") is True and bool(probe.get("denied")) and
                    all(row.get("status") == 403 for row in probe["denied"]), "Smoke de acceso incompleto.")
    # El builder público sólo se importa para enumerar; no ejecutamos sus validadores con dependencias.
    spec = importlib.util.spec_from_file_location("promotion_builder", root / "tools/build_release.py")
    require(spec is not None and spec.loader is not None, "No se pudo cargar el enumerador público de paquetes.")
    assert spec is not None and spec.loader is not None
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    candidates = builder.collect_files(root)
    tracked = tree(root, state["candidate_sha"])
    names = {path.relative_to(root).as_posix() for path in candidates}
    require(names <= tracked.keys() and "PUBLICAR.md" in names, "El paquete incluye archivos ignorados o falta PUBLICAR.md.")
    integration = {p.relative_to(root).as_posix() for p in builder.integration_files(candidates, root)}
    require("PUBLICAR.md" in integration, "PUBLICAR.md debe estar también en INTEGRATION_DOCS.")
    app = {name for name in names if name.startswith("menu_compra/")}
    require(app == set(tree(root, state["main_old_sha"], "menu_compra")), "El instalador omite archivos de la app estable.")
    version = state["stable_version"]
    filenames = {"source": f"menu-compra-ha-{version}.zip", "integration": f"menu-compra-ha-{version}-integracion.zip",
                 "app": f"menu-compra-ha-{builder.APP_VERSION}-instalar.zip"}
    payload = {kind: one_suffix(py, "ci-dist/" + filename) for kind, filename in filenames.items()}
    check_zip_content(payload["source"], names, tracked, "menu-compra-ha/")
    check_zip_content(payload["integration"], integration, tracked)
    check_zip_content(payload["app"], app, tracked)
    public = {filenames[kind]: payload[kind] for kind in ("integration", "source")}
    public["SHA256SUMS"] = "".join(f"{digest(data)}  {name}\n" for name, data in sorted(public.items())).encode("ascii")
    # El instalador se verifica pero NO se vuelve a publicar con el mismo nombre histórico.
    state["evidence"] = {"runs": runs, "junit_counts": counts, "core_checks": core["check_count"],
                         "requires_app_update": False, "installer_sha256": digest(payload["app"])}
    state["public_assets"] = {name: digest(data) for name, data in public.items()}
    save(root, state)
    return public


def release_for_state(api, state, missing=False):
    release = api.get(PREFIX + "/releases/tags/" + state["stable_tag"], missing=missing)
    if release is not None:
        # Recuperar una creación interrumpida entre POST y la escritura del estado.
        marker = "<!-- promotion:" + state["promotion_id"] + " -->"
        if not state.get("release_id") and release.get("draft") is True and marker in (release.get("body") or ""):
            require(release.get("author", {}).get("login") == OWNER, "Borrador de otro autor.")
            state["release_id"] = release["id"]
        require(release.get("id") == state.get("release_id") and release.get("target_commitish") == state["candidate_sha"] and
                release.get("tag_name") == state["stable_tag"] and release.get("prerelease") is False,
                "La release existente no es el borrador propio de esta promoción; no se modifica.")
    return release


def verify_assets(api, release, hashes, allow_missing=False):
    assets = api.pages(PREFIX + f"/releases/{release['id']}/assets")
    names = [a["name"] for a in assets]
    require(len(names) == len(set(names)) and set(names) <= set(hashes), "Assets duplicados o ajenos; no se borran ni sustituyen.")
    if not allow_missing:
        require(set(names) == set(hashes), "Faltan assets de la release.")
    for asset in assets:
        require(asset.get("state") == "uploaded" and
                digest(api.get(PREFIX + f"/releases/assets/{asset['id']}", raw=True, asset=True)) == hashes[asset["name"]],
                "Asset remoto distinto o incompleto: bloqueado, no se sobrescribe.")
    return set(names)


def check_remote_candidate(api, state):
    require(ref_sha(api, state["branch"]) == state["candidate_sha"], "La rama candidata remota no coincide exactamente.")


def publish(root, args, api=None):
    versions(args.beta_tag, args.stable_version)
    state = read_state(root, args.beta_tag, args.stable_version)
    verify_candidate(root, state)
    if api is None:
        api, _ = authenticate(root)
    api.identity()
    check_remote_candidate(api, state)
    remote_guards(api, state, allow_main=True)
    existing = release_for_state(api, state, missing=True)
    if existing is not None and not existing["draft"]:
        # Tras interrupción sólo completar el FF pendiente; jamás reescribir una release pública.
        require(bool(state.get("public_assets")), "Falta evidencia local de los assets publicados.")
        require(wait_ci(api, state, args.timeout) == state.get("evidence", {}).get("runs"),
                "La CI publicada cambió o falta su evidencia: no se avanza main.")
        verify_assets(api, existing, state["public_assets"])
    else:
        runs = wait_ci(api, state, args.timeout)
        payload = collect_payload(root, api, state, runs)
        verify_candidate(root, state)
        remote_guards(api, state)
        check_remote_candidate(api, state)
        # Releer CI tras descargar para detectar re-runs, cancelaciones y carreras.
        require(wait_ci(api, state, 0) == runs, "La CI cambió durante la verificación. Reintenta publish.")
        tag_ref = api.get(PREFIX + "/git/ref/tags/" + state["stable_tag"], missing=True)
        if tag_ref is None:
            state["tag_intent"] = True
            save(root, state)
            api.request("POST", PREFIX + "/git/refs", {"ref": "refs/tags/" + state["stable_tag"], "sha": state["candidate_sha"]})
        else:
            require((state.get("tag_created") or state.get("tag_intent")) and tag_ref["object"]["type"] == "commit" and
                    tag_ref["object"]["sha"] == state["candidate_sha"], "El tag estable ya existe y no es propio.")
        require(commit_sha(api, state["stable_tag"]) == state["candidate_sha"], "Lectura del nuevo tag incorrecta.")
        state["tag_created"] = True
        save(root, state)
        if existing is None:
            body = (f"Integración {state['stable_version']}, promoción de {state['beta_tag']}.\n\n"
                    "App estable sin cambios; requires_app_update: false. Instala la integración y reinicia Core. "
                    "No actualices ni reinstales la app. La rama Supervisor #beta no cambia.\n\n"
                    f"Candidato: {state['candidate_sha']}\n\n"
                    f"CI: https://github.com/{REPO}/actions/runs/{runs['ci.yml']['id']}\n"
                    f"HACS: https://github.com/{REPO}/actions/runs/{runs['hacs.yml']['id']}\n\n"
                    "No certifica Telegram real ni instalación en tu HA. Procedimiento: PUBLICAR.md.\n\n"
                    "<!-- promotion:" + state["promotion_id"] + " -->")
            existing = api.request("POST", PREFIX + "/releases", {
                "tag_name": state["stable_tag"], "target_commitish": state["candidate_sha"],
                "name": "Integración " + state["stable_version"], "body": body,
                "draft": True, "prerelease": False, "make_latest": "false", "generate_release_notes": False})
            state["release_id"] = existing["id"]
            save(root, state)
            existing = release_for_state(api, state)
            require(existing["draft"] is True, "La nueva release no es un borrador.")
        present = verify_assets(api, existing, state["public_assets"], allow_missing=True)
        for name, data in payload.items():
            if name not in present:
                url = existing["upload_url"].split("{", 1)[0] + "?" + urllib.parse.urlencode({"name": name})
                api.request("POST", url, data)
                verify_assets(api, existing, state["public_assets"], allow_missing=True)
        verify_assets(api, existing, state["public_assets"])
        remote_guards(api, state)
        check_remote_candidate(api, state)
        require(wait_ci(api, state, 0) == runs, "La CI cambió antes de publicar.")
        api.request("PATCH", PREFIX + f"/releases/{existing['id']}", {
            "tag_name": state["stable_tag"], "target_commitish": state["candidate_sha"],
            "draft": False, "prerelease": False, "make_latest": "true"})
        existing = release_for_state(api, state)
        require(not existing["draft"], "No se confirmó la publicación de Core.")
        verify_assets(api, existing, state["public_assets"])
    require(commit_sha(api, state["stable_tag"]) == state["candidate_sha"], "El tag estable no apunta al candidato.")
    require(api.get(PREFIX + "/releases/latest")["id"] == existing["id"], "latest no es la nueva release estable.")
    remote_guards(api, state, allow_main=True)
    main = ref_sha(api, "main")
    if main == state["main_old_sha"]:
        require(git(root, "merge-base", state["main_old_sha"], state["candidate_sha"]) == state["main_old_sha"],
                "No se puede avanzar main por fast-forward.")
        api.request("PATCH", PREFIX + "/git/refs/heads/main", {"sha": state["candidate_sha"], "force": False})
    require(ref_sha(api, "main") == state["candidate_sha"], "La lectura de main no confirma el fast-forward.")
    state["complete"] = True
    save(root, state)
    verify(root, args, api)
    return state


def verify(root, args, api=None):
    versions(args.beta_tag, args.stable_version)
    state = read_state(root, args.beta_tag, args.stable_version)
    verify_candidate(root, state)
    api = api or readonly_api(root)
    remote_guards(api, state, allow_main=True)
    check_remote_candidate(api, state)
    require(state.get("public_assets"), "Aún no hay assets verificados para esta promoción.")
    release = release_for_state(api, state)
    verify_assets(api, release, state["public_assets"])
    require(commit_sha(api, state["stable_tag"]) == state["candidate_sha"], "Tag estable distinto al candidato.")
    require(not release["draft"] and api.get(PREFIX + "/releases/latest")["id"] == release["id"] and
            ref_sha(api, "main") == state["candidate_sha"],
            "Promoción incompleta: usa publish para reanudar; verify no modifica nada.")
    return state


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "publish", "verify"):
        command = commands.add_parser(name, help={"prepare": "Commit candidato; sólo sube su rama (no main).",
                                                 "publish": "Espera CI, publica estable y después avanza main FF.",
                                                 "verify": "Verifica publicación sin escribir en GitHub."}[name])
        command.add_argument("--beta-tag", required=True, help="Tag prerelease publicado, p. ej. v1.3.0b1.")
        command.add_argument("--stable-version", required=True, help="Versión estable X.Y.Z, p. ej. 1.3.0.")
        if name == "prepare":
            command.add_argument("--no-push", action="store_true", help="Crea commit/estado local sin escribir en GitHub; no necesita token.")
        if name == "publish":
            command.add_argument("--timeout", type=int, default=5400, help="Segundos máximos esperando CI (por defecto 5400); jamás la omite.")
    args = parser.parse_args(argv)
    try:
        require(sys.version_info >= (3, 14), "Usa Python 3.14 o uv run --python 3.14 python.")
        if args.command == "publish":
            require(args.timeout >= 0, "--timeout no puede ser negativo.")
        result = {"prepare": prepare, "publish": publish, "verify": verify}[args.command](ROOT, args)
        print(json.dumps({"command": args.command, "candidate_sha": result["candidate_sha"],
                          "branch": result["branch"], "stable_tag": result["stable_tag"],
                          "requires_app_update": False, "complete": result.get("complete", False)}, ensure_ascii=False, indent=2))
        return 0
    except (Stop, ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError, ET.ParseError, zipfile.BadZipFile) as error:
        # Sólo Stop contiene mensajes controlados; errores de librerías pueden incluir URLs/headers.
        message = str(error) if isinstance(error, Stop) else "Datos, entorno o respuesta incompatibles; operación bloqueada sin omitir controles."
        print("ERROR: " + message, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Interrumpido. Conserva build/promotion-*.json y usa publish/verify para reanudar.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
