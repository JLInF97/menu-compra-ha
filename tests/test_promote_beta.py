"""Git real + GitHub HTTP fixture. Nunca necesita red externa ni credenciales."""
from copy import deepcopy
import io
import json
from pathlib import Path
import subprocess
import threading
from types import SimpleNamespace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import urllib.parse
import urllib.request
import zipfile

import pytest
from tools import promote_beta as p


BETA = "v1.3.0b1"
STABLE = "1.3.0"


def packed(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, value in files.items():
            info = zipfile.ZipInfo("fixture")
            info.filename = name  # No normalizar rutas inseguras al crear la fixture en Windows.
            archive.writestr(info, value)
    return stream.getvalue()


def rendered(data):
    return json.dumps(data).encode()


class Provider:
    """Servidor REST simulado con writes auditables, refs y bytes independientes."""
    def __init__(self):
        self.refs = {}
        self.releases = {}
        self.assets = {}
        self.latest = 1
        self.runs = {}
        self.jobs = {}
        self.artifacts = []
        self.artifact_bytes = {}
        self.calls = []
        self.fail_main = False
        self.tamper_upload = False

    def reply(self, method, url, body):
        parsed = urllib.parse.urlsplit(url)
        path = urllib.parse.unquote(parsed.path)
        query = urllib.parse.parse_qs(parsed.query)
        self.calls.append((method, path, deepcopy(body)))
        prefix = p.PREFIX
        if path == "/user":
            return 200, {"login": p.OWNER, "id": 123}
        if path == prefix:
            return 200, {"full_name": p.REPO, "permissions": {"push": True}}
        tail = path.removeprefix(prefix)
        if tail == "/git/matching-refs/tags/":
            return 200, [{"ref": ref, "object": {"type": "commit", "sha": sha}}
                         for ref, sha in self.refs.items() if ref.startswith("refs/tags/")]
        if tail.startswith("/git/ref/"):
            ref = "refs/" + tail.removeprefix("/git/ref/")
            return (200, {"ref": ref, "object": {"type": "commit", "sha": self.refs[ref]}}) if ref in self.refs else (404, {})
        if tail == "/git/refs" and method == "POST":
            if body["ref"] in self.refs:
                return 422, {}
            self.refs[body["ref"]] = body["sha"]
            return 201, {"object": {"sha": body["sha"]}}
        if tail == "/git/refs/heads/main" and method == "PATCH":
            assert body["force"] is False
            if self.fail_main:
                return 409, {}
            self.refs["refs/heads/main"] = body["sha"]
            return 200, {"object": {"sha": body["sha"]}}
        if tail == "/releases/latest":
            return 200, self.releases[self.latest]
        if tail.startswith("/releases/tags/"):
            tag = tail.removeprefix("/releases/tags/")
            rows = [r for r in self.releases.values() if r["tag_name"] == tag]
            return (200, rows[0]) if rows else (404, {})
        if tail == "/releases" and method == "GET":
            return 200, list(self.releases.values())
        if tail == "/releases" and method == "POST":
            index = max(self.releases) + 1
            release = dict(body, id=index, author={"login": p.OWNER},
                           upload_url=f"https://uploads.github.com{prefix}/releases/{index}/assets{{?name,label}}")
            self.releases[index] = release
            return 201, release
        if tail.startswith("/releases/assets/"):
            return 200, self.assets[int(tail.rsplit("/", 1)[1])]["bytes"]
        if tail.startswith("/releases/") and tail.endswith("/assets"):
            rid = int(tail.split("/")[2])
            if method == "GET":
                return 200, [{k: v for k, v in a.items() if k not in {"bytes", "release"}}
                             for a in self.assets.values() if a["release"] == rid]
            index = max(self.assets, default=0) + 1
            payload = body + b"corrupt" if self.tamper_upload else body
            self.assets[index] = {"id": index, "name": query["name"][0], "size": len(payload), "bytes": payload,
                                  "release": rid, "state": "uploaded"}
            return 201, {"id": index}
        if tail.startswith("/releases/") and method == "PATCH":
            rid = int(tail.rsplit("/", 1)[1])
            self.releases[rid].update(body)
            if body.get("make_latest") == "true":
                self.latest = rid
            return 200, self.releases[rid]
        if tail.startswith("/actions/workflows/"):
            workflow = tail.split("/")[3]
            return 200, {"workflow_runs": self.runs.get(workflow, []), "total_count": len(self.runs.get(workflow, []))}
        if tail.startswith("/actions/runs/") and tail.endswith("/jobs"):
            run_id = int(tail.split("/")[3])
            return 200, {"jobs": self.jobs[run_id], "total_count": len(self.jobs[run_id])}
        if tail.startswith("/actions/runs/") and tail.endswith("/artifacts"):
            return 200, {"artifacts": self.artifacts, "total_count": len(self.artifacts)}
        if tail.startswith("/actions/artifacts/"):
            return 200, self.artifact_bytes[int(tail.split("/")[3])]
        raise AssertionError((method, path))


@pytest.fixture
def api():
    provider = Provider()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            self.handle_request()

        def do_POST(self):
            self.handle_request()

        def do_PATCH(self):
            self.handle_request()

        def handle_request(self):
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            if body and self.headers.get("Content-Type") == "application/json":
                body = json.loads(body)
            status, data = provider.reply(self.command, self.path, body or None)
            data = data if isinstance(data, bytes) else rendered(data)
            self.send_response(status)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    client = p.GitHub("fixture-not-a-credential")
    real_opener = urllib.request.build_opener()

    class LoopbackOpener:
        def open(self, request, timeout):
            # Sólo el transporte se redirige; el código de producción valida URL/headers y parsea HTTP real.
            parts = urllib.parse.urlsplit(request.full_url)
            target = f"http://127.0.0.1:{server.server_port}" + parts.path + ("?" + parts.query if parts.query else "")
            headers = dict(request.headers)
            if "/actions/artifacts/" in parts.path:
                assert headers["Accept"] == "application/vnd.github+json"
            if "/releases/assets/" in parts.path:
                assert headers["Accept"] == "application/octet-stream"
            return real_opener.open(urllib.request.Request(target, data=request.data, headers=headers,
                                                           method=request.method), timeout=timeout)

    client.opener = LoopbackOpener()
    yield client, provider
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)


@pytest.fixture
def repository(tmp_path, monkeypatch, api):
    root = tmp_path / "checkout"
    upstream = tmp_path / "upstream"
    upstream.mkdir()
    subprocess.run(["git", "init", "-b", "main", str(upstream)], check=True, capture_output=True)

    def write(name, data):
        path = upstream / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding="utf-8", newline="\n")

    write(".gitignore", "build/\n__pycache__/\n")
    write(".gitattributes", "* text=auto eol=lf\n")
    write(p.MANIFEST, json.dumps({"domain": "menu_compra", "version": "1.2.1", "config_flow": True,
                                "documentation": f"https://github.com/{p.REPO}/blob/main/HA_TELEGRAM.md"}, indent=2) + "\n")
    for name in p.DOCS:
        write(name, "# Fixture documentation\n\nIntegración 1.2.1\n\n## Historia\n\nNo cambiar 1.2.1b1.\n")
    write(p.CHANGELOG, "# Cambios\n\n## 1.2.1 · estable\n\nHistoria 1.2.1b1.\n")
    write("menu_compra/config.yaml", "version: 1.1.1\n")
    write("menu_compra/Dockerfile", "FROM fixture\n")
    write("repository.yaml", "name: fixture\n")
    write("hacs.json", '{"zip_release": false}\n')
    write(".github/workflows/ci.yml", "name: fixture-ci\n")
    write(".github/workflows/hacs.yml", "name: fixture-hacs\n")
    write("PUBLICAR.md", "# Publicar fixture\n")
    write("tools/build_release.py", '''from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
APP_VERSION = "1.1.1"
def collect_files(root=ROOT):
    return [p for p in root.rglob("*") if p.is_file() and not any(
        part in {".git", "build", "__pycache__"} for part in p.relative_to(root).parts)]
def integration_files(files, root=ROOT):
    return [p for p in files if p.relative_to(root).as_posix().startswith("custom_components/")
            or p.name == "PUBLICAR.md"]
''')
    p.git(upstream, "add", ".")
    p.git(upstream, "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid", "commit", "-m", "stable fixture")
    main_sha = p.git(upstream, "rev-parse", "HEAD")
    p.git(upstream, "tag", "v1.2.1")
    p.git(upstream, "switch", "-c", "feature-fixture")
    manifest = json.loads((upstream / p.MANIFEST).read_text())
    manifest.update(version="1.3.0b1", documentation=f"https://github.com/{p.REPO}/blob/feat/telegram-compra-1.3.0/HA_TELEGRAM.md")
    write(p.MANIFEST, json.dumps(manifest, indent=2) + "\n")
    for name in p.DOCS:
        write(name, "# Fixture beta\n\nIntegración 1.3.0b1\n\n## Historia\n\nNo cambiar 1.2.1b1.\n")
    p.git(upstream, "add", ".")
    p.git(upstream, "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid", "commit", "-m", "beta fixture")
    beta_sha = p.git(upstream, "rev-parse", "HEAD")
    p.git(upstream, "tag", BETA)
    subprocess.run(["git", "clone", str(upstream), str(root)], check=True, capture_output=True)
    p.git(root, "remote", "set-url", "origin", f"https://github.com/{p.REPO}.git")
    p.git(root, "switch", "-c", "release/fixture", BETA)
    real_git = p.git

    def local_fetch(root_arg, *args, **kwargs):
        if args == ("fetch", "--no-tags", "origin", "main"):
            return real_git(root_arg, "fetch", "--no-tags", str(upstream), "main", **kwargs)
        return real_git(root_arg, *args, **kwargs)

    monkeypatch.setattr(p, "git", local_fetch)
    client, provider = api
    provider.refs = {"refs/heads/main": main_sha, "refs/heads/beta": "b" * 40,
                     "refs/tags/v1.2.1": main_sha, "refs/tags/" + BETA: beta_sha}
    for index, tag, sha, prerelease in ((1, "v1.2.1", main_sha, False), (2, BETA, beta_sha, True)):
        provider.releases[index] = {"id": index, "tag_name": tag, "target_commitish": sha,
                                    "name": tag, "body": "fixture", "draft": False, "prerelease": prerelease}
    provider.assets[1] = {"id": 1, "name": "historical.zip", "size": 13, "state": "uploaded",
                          "release": 1, "bytes": b"history-bytes"}
    args = SimpleNamespace(beta_tag=BETA, stable_version=STABLE, no_push=True, timeout=0)
    return root, client, provider, args


def prepared(repository):
    root, client, provider, args = repository
    state = p.prepare(root, args, client)
    provider.refs["refs/heads/" + state["branch"]] = state["candidate_sha"]
    return root, client, provider, args, state


def install_ci(root, provider, state):
    for index, workflow in enumerate(p.JOB_NAMES, 10):
        provider.runs[workflow] = [{"id": index, "run_attempt": 1, "path": ".github/workflows/" + workflow,
                                    "head_sha": state["candidate_sha"], "head_branch": state["branch"],
                                    "event": "push", "status": "completed", "conclusion": "success"}]
        provider.jobs[index] = [{"name": name, "status": "completed", "conclusion": "success",
                                "steps": [{"name": "Fixture completed step", "status": "completed", "conclusion": "success"}]}
                               for name in p.JOB_NAMES[workflow]]
    names = p.tree(root, state["candidate_sha"])
    files = {name: p.read_at(root, "HEAD", name) for name in names}
    integration = {name: data for name, data in files.items() if name.startswith("custom_components/") or name == "PUBLICAR.md"}
    app = {name: data for name, data in files.items() if name.startswith("menu_compra/")}
    xml = b'<testsuites><testsuite tests="1" failures="0" errors="0" skipped="0"><testcase name="fixture"/></testsuite></testsuites>'
    py = {"ci-dist/menu-compra-ha-1.3.0.zip": packed({"menu-compra-ha/" + k: v for k, v in files.items()}),
          "ci-dist/menu-compra-ha-1.3.0-integracion.zip": packed(integration),
          "ci-dist/menu-compra-ha-1.1.1-instalar.zip": packed(app),
          "test-evidence/pytest.xml": xml, "ci-release-evidence/pytest-extracted.xml": xml,
          "ci-release-evidence/pytest-integration-extracted.xml": xml}
    for directory in ("browser-evidence", "ci-release-evidence"):
        for scenario, filename in (("regresion", "navegador.json"), ("conexion-ha", "conexion-ha.json"),
                                   ("branding", "branding.json"), ("enlace-automatico", "enlace-automatico.json")):
            py[f"{directory}/{scenario}/{filename}"] = rendered({"success": True, "passed": True, "cases": ["fixture"]})
    core = {"success": True, "core_version": "2026.11.1", "real_core_helpers_and_registries": True,
            "http_shopping_and_writes_fixture": True, "checks": sorted(p.CORE_CHECKS), "check_count": len(p.CORE_CHECKS)}
    bundles = {"pruebas-python-3.14": py, "telegram-core-2026.11.1": {"telegram-native.json": rendered(core)}}
    for arch in ("amd64", "arm64"):
        probe = {"bridge_disabled": True, "denied": [{"status": 403}]}
        bundles["contenedor-" + arch] = {f"container-{arch}.json": rendered({
            "status": "passed", "platform": "linux/" + arch, "image_platform": "linux/" + arch,
            "published_ports": False, "cleanup_errors": [], "persistence": {"volume_probe": "ok"},
            "before_restart": probe, "after_restart": probe})}
    for index, (name, content) in enumerate(bundles.items(), 20):
        data = packed(content)
        provider.artifact_bytes[index] = data
        provider.artifacts.append({"id": index, "name": name, "expired": False, "digest": "sha256:" + p.digest(data),
                                   "workflow_run": {"id": 10, "head_sha": state["candidate_sha"], "head_branch": state["branch"]}})


def rewrite_artifact(provider, artifact_name, transform):
    record = next(a for a in provider.artifacts if a["name"] == artifact_name)
    files = p.unzip(provider.artifact_bytes[record["id"]])
    transform(files)
    data = packed(files)
    record["digest"] = "sha256:" + p.digest(data)
    provider.artifact_bytes[record["id"]] = data


@pytest.mark.parametrize("beta,stable", [("1.3.0b1", "1.3.0"), ("v1.3.0", "1.3.0"),
                                        ("v01.3.0b1", "1.3.0"), ("v1.3.0b0", "1.3.0"),
                                        ("v1.3.0b1", "1.4.0"), ("v1.3.0b1", "v1.3.0")])
def test_versions_reject_without_normalizing(beta, stable):
    with pytest.raises(p.Stop):
        p.versions(beta, stable)


@pytest.mark.parametrize("beta", ["v1.3.0b1", "v1.3.0-beta.2", "v1.3.0-rc.3"])
def test_versions_accept(beta):
    assert p.versions(beta, STABLE) == beta[1:]


def test_prepare_no_push_real_clone_and_idempotent(repository):
    root, client, provider, args = repository
    baseline = deepcopy(provider.refs)
    state = p.prepare(root, args, client)
    assert provider.refs == baseline
    assert not any(method != "GET" for method, *_ in provider.calls)
    assert p.git(root, "status", "--porcelain") == ""
    assert p.git(root, "diff", state["main_old_sha"], "HEAD", "--", "menu_compra", "repository.yaml") == ""
    assert set(p.git(root, "diff", "--name-only", BETA, "HEAD").splitlines()) == p.ALLOWED
    assert p.git(root, "show", "-s", "--format=%ae").endswith("@users.noreply.github.com")
    assert "fixture-not-a-credential" not in p.state_path(root, STABLE).read_text()
    assert "No cambiar 1.2.1b1." in (root / "README.md").read_text()
    assert json.loads((root / p.MANIFEST).read_text())["documentation"].endswith("/blob/main/HA_TELEGRAM.md")
    assert p.prepare(root, args, client)["candidate_sha"] == state["candidate_sha"]


def test_prepare_accepts_manifest_already_stable(repository):
    root, client, provider, args = repository
    manifest = json.loads((root / p.MANIFEST).read_text())
    manifest["version"] = STABLE
    (root / p.MANIFEST).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    p.git(root, "add", p.MANIFEST)
    p.git(root, "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid", "commit", "--amend", "--no-edit")
    p.git(root, "tag", "-f", BETA)
    provider.refs["refs/tags/" + BETA] = p.git(root, "rev-parse", "HEAD")
    state = p.prepare(root, args, client)
    assert json.loads((root / p.MANIFEST).read_text())["version"] == STABLE
    assert state["beta_sha"] != state["candidate_sha"]


@pytest.mark.parametrize("mutation,expected", [("dirty", "limpio"), ("main", "rama nueva"),
                                               ("origin", "origin"), ("stable-release", "prerelease pública"),
                                               ("moved-tag", "no coincide"), ("app", "cambia la app"),
                                               ("metadata", "metadatos"), ("workflow", "distribución/CI")])
def test_prepare_guards(repository, mutation, expected):
    root, client, provider, args = repository
    if mutation == "dirty":
        (root / "untracked.txt").write_text("no")
    elif mutation == "main":
        p.git(root, "branch", "-m", "main")
    elif mutation == "origin":
        p.git(root, "remote", "set-url", "origin", "https://github.com/other/menu-compra-ha.git")
    elif mutation == "stable-release":
        provider.releases[2]["prerelease"] = False
    elif mutation == "moved-tag":
        provider.refs["refs/tags/" + BETA] = "a" * 40
    else:
        if mutation == "app":
            target = "menu_compra/config.yaml"
            (root / target).write_text("version: 2.0.0\n")
        elif mutation == "workflow":
            target = ".github/workflows/ci.yml"
            (root / target).write_text("run: echo bypass\n")
        else:
            target = p.MANIFEST
            data = json.loads((root / target).read_text())
            data["requirements"] = ["unexpected"]
            (root / target).write_text(json.dumps(data))
        p.git(root, "add", target)
        p.git(root, "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid", "commit", "--amend", "--no-edit")
        p.git(root, "tag", "-f", BETA)
        provider.refs["refs/tags/" + BETA] = p.git(root, "rev-parse", "HEAD")
    with pytest.raises(p.Stop, match=expected):
        p.prepare(root, args, client)
    assert not any(method != "GET" for method, *_ in provider.calls)


def test_full_publish_http_fixtures_order_and_readback(repository):
    root, client, provider, args, state = prepared(repository)
    install_ci(root, provider, state)
    before = deepcopy(provider.refs)
    result = p.publish(root, args, client)
    assert result["complete"] is True
    assert provider.refs["refs/heads/main"] == result["candidate_sha"]
    for name, sha in before.items():
        if name != "refs/heads/main":
            assert provider.refs[name] == sha
    stable = provider.releases[provider.latest]
    assert stable["prerelease"] is False and stable["draft"] is False and stable["make_latest"] == "true"
    assets = [a["name"] for a in provider.assets.values() if a["release"] == stable["id"]]
    assert set(assets) == {"menu-compra-ha-1.3.0.zip", "menu-compra-ha-1.3.0-integracion.zip", "SHA256SUMS"}
    writes = [(method, path, body) for method, path, body in provider.calls if method != "GET"]
    publish_index = next(i for i, (_, path, body) in enumerate(writes) if path.endswith("/releases/3") and body.get("draft") is False)
    main_index = next(i for i, (_, path, _) in enumerate(writes) if path.endswith("/refs/heads/main"))
    assert publish_index < main_index
    calls_before = len(writes)
    p.verify(root, args, client)
    p.publish(root, args, client)
    assert len([c for c in provider.calls if c[0] != "GET"]) == calls_before


@pytest.mark.parametrize("mutation", ["wrong-sha", "tag-ref", "failed-job", "missing-job", "skipped-step", "failed-run", "absent-run"])
def test_no_ci_bypass(repository, mutation):
    root, client, provider, args, state = prepared(repository)
    install_ci(root, provider, state)
    run = provider.runs["ci.yml"][0]
    if mutation == "wrong-sha":
        run["head_sha"] = "f" * 40
    elif mutation == "tag-ref":
        run["head_branch"] = BETA
    elif mutation == "failed-job":
        provider.jobs[10][0]["conclusion"] = "failure"
    elif mutation == "missing-job":
        provider.jobs[10].pop()
    elif mutation == "skipped-step":
        provider.jobs[10][0]["steps"][0]["conclusion"] = "skipped"
    elif mutation == "failed-run":
        run["conclusion"] = "failure"
    else:
        provider.runs["hacs.yml"] = []
    with pytest.raises(p.Stop):
        p.publish(root, args, client)
    assert not any(method != "GET" for method, *_ in provider.calls)


def test_tag_run_does_not_shadow_candidate_run(repository):
    root, client, provider, args, state = prepared(repository)
    install_ci(root, provider, state)
    tagrun = dict(provider.runs["ci.yml"][0], id=999, head_branch=BETA, conclusion="failure")
    provider.runs["ci.yml"].append(tagrun)
    assert p.wait_ci(client, state, 0)["ci.yml"]["id"] == 10


@pytest.mark.parametrize("mutation", ["source", "installer", "junit", "core-missing-scope", "core-missing-new", "container", "artifact-sha"])
def test_bad_evidence_never_creates_tag(repository, mutation):
    root, client, provider, args, state = prepared(repository)
    install_ci(root, provider, state)
    if mutation in {"source", "installer", "junit"}:
        def alter(files):
            if mutation == "junit":
                files["test-evidence/pytest.xml"] = b'<testsuite tests="1"><testcase><skipped/></testcase></testsuite>'
            else:
                name = "ci-dist/menu-compra-ha-1.3.0.zip" if mutation == "source" else "ci-dist/menu-compra-ha-1.1.1-instalar.zip"
                inner = p.unzip(files[name])
                key = next(iter(inner))
                inner[key] += b"bad-bytes"
                files[name] = packed(inner)
        rewrite_artifact(provider, "pruebas-python-3.14", alter)
    elif mutation.startswith("core"):
        def alter_core(files):
            report = json.loads(files["telegram-native.json"])
            target = "multiple-origins-credentials-services-and-telegram-chats-remain-scoped" if mutation.endswith("scope") else next(
                c for c in report["checks"] if c.startswith("native-comma-buy"))
            report["checks"].remove(target)
            report["check_count"] = len(report["checks"])
            files["telegram-native.json"] = rendered(report)
        rewrite_artifact(provider, "telegram-core-2026.11.1", alter_core)
    elif mutation == "container":
        rewrite_artifact(provider, "contenedor-arm64", lambda files: files.update({"container-arm64.json": rendered({"status": "failed"})}))
    else:
        provider.artifacts[0]["workflow_run"]["head_sha"] = "f" * 40
    with pytest.raises(p.Stop):
        p.publish(root, args, client)
    assert "refs/tags/v1.3.0" not in provider.refs
    assert not any(method != "GET" for method, *_ in provider.calls)


@pytest.mark.parametrize("mutation", ["main", "latest", "historical-bytes", "beta", "candidate"])
def test_races_block_before_write(repository, mutation):
    root, client, provider, args, state = prepared(repository)
    install_ci(root, provider, state)
    if mutation == "main":
        provider.refs["refs/heads/main"] = "a" * 40
    elif mutation == "latest":
        provider.latest = 2
    elif mutation == "historical-bytes":
        provider.assets[1]["bytes"] = b"modified-history"
    elif mutation == "beta":
        provider.refs["refs/heads/beta"] = "a" * 40
    else:
        provider.refs["refs/heads/" + state["branch"]] = "a" * 40
    with pytest.raises(p.Stop):
        p.publish(root, args, client)
    assert not any(method != "GET" for method, *_ in provider.calls)


def test_public_core_then_resume_main_without_rewriting_release(repository):
    root, client, provider, args, state = prepared(repository)
    install_ci(root, provider, state)
    provider.fail_main = True
    with pytest.raises(p.Stop, match="HTTP 409"):
        p.publish(root, args, client)
    assert provider.latest == 3 and provider.releases[3]["draft"] is False
    assert provider.refs["refs/heads/main"] == state["main_old_sha"]
    provider.fail_main = False
    provider.calls.clear()
    assert p.publish(root, args, client)["complete"]
    writes = [c for c in provider.calls if c[0] != "GET"]
    assert len(writes) == 1 and writes[0][1].endswith("/refs/heads/main")


def test_upload_corruption_leaves_own_draft_and_never_overwrites(repository):
    root, client, provider, args, state = prepared(repository)
    install_ci(root, provider, state)
    provider.tamper_upload = True
    with pytest.raises(p.Stop, match="Asset remoto distinto"):
        p.publish(root, args, client)
    assert provider.releases[3]["draft"] is True
    assert provider.latest == 1
    assert provider.refs["refs/heads/main"] == state["main_old_sha"]
    provider.tamper_upload = False
    provider.calls.clear()
    with pytest.raises(p.Stop, match="Asset remoto distinto"):
        p.publish(root, args, client)
    assert not any(method != "GET" for method, *_ in provider.calls)


def test_resume_own_draft_with_missing_assets(repository, monkeypatch):
    root, client, provider, args, state = prepared(repository)
    install_ci(root, provider, state)
    original_request = client.request
    posted = 0

    def interrupt(method, path, *a, **kw):
        nonlocal posted
        if method == "POST" and path.startswith("https://uploads"):
            posted += 1
            if posted == 2:
                raise p.Stop("fixture interruption")
        return original_request(method, path, *a, **kw)

    monkeypatch.setattr(client, "request", interrupt)
    with pytest.raises(p.Stop, match="fixture interruption"):
        p.publish(root, args, client)
    first_asset_ids = set(provider.assets)
    monkeypatch.setattr(client, "request", original_request)
    assert p.publish(root, args, client)["complete"]
    assert first_asset_ids <= provider.assets.keys()
    assert len(provider.releases) == 3


def test_unauthorized_identity_and_external_host(api):
    client, provider = api
    assert client.identity()["login"] == p.OWNER
    with pytest.raises(p.Stop, match="Destino"):
        client.get("https://attacker.invalid/steal")
    provider.releases.clear()


def test_redirect_strips_authorization_and_blocks_http():
    handler = p.NoCredentialRedirect()
    req = urllib.request.Request("https://api.github.com/resource", headers={"Authorization": "Bearer secret"})
    redir = handler.redirect_request(req, None, 302, "Found", {}, "https://storage.example/file")
    assert not any(key.lower() == "authorization" for key in redir.headers)
    with pytest.raises(p.Stop, match="HTTPS"):
        handler.redirect_request(req, None, 302, "Found", {}, "http://storage.example/file")


@pytest.mark.parametrize("name", ["../escape", "/absolute", "C:/absolute", "folder\\escape"])
def test_unsafe_zip_member(name):
    with pytest.raises(p.Stop):
        p.unzip(packed({name: b"fixture"}))


def test_readonly_verify_incomplete(repository):
    root, client, provider, args, _ = prepared(repository)
    with pytest.raises(p.Stop, match="Aún no hay assets"):
        p.verify(root, args, client)
    assert not any(method != "GET" for method, *_ in provider.calls)


def test_draft_creation_interruption_is_recognized_by_saved_marker(repository, monkeypatch):
    root, client, provider, args, state = prepared(repository)
    install_ci(root, provider, state)
    original_request = client.request

    def interrupt(method, path, *a, **kw):
        reply = original_request(method, path, *a, **kw)
        if method == "POST" and path == p.PREFIX + "/releases":
            raise p.Stop("fixture lost POST response")
        return reply

    monkeypatch.setattr(client, "request", interrupt)
    with pytest.raises(p.Stop, match="lost POST"):
        p.publish(root, args, client)
    assert "release_id" not in p.read_state(root, BETA, STABLE)
    assert provider.releases[3]["draft"]
    monkeypatch.setattr(client, "request", original_request)
    assert p.publish(root, args, client)["complete"]
    assert len(provider.releases) == 3


def test_tag_creation_interruption_resumes_without_replacing_tag(repository, monkeypatch):
    root, client, provider, args, state = prepared(repository)
    install_ci(root, provider, state)
    original_request = client.request

    def interrupt(method, path, *a, **kw):
        reply = original_request(method, path, *a, **kw)
        if method == "POST" and path == p.PREFIX + "/git/refs":
            raise p.Stop("fixture lost tag response")
        return reply

    monkeypatch.setattr(client, "request", interrupt)
    with pytest.raises(p.Stop, match="lost tag"):
        p.publish(root, args, client)
    assert p.read_state(root, BETA, STABLE)["tag_intent"]
    assert provider.refs["refs/tags/v1.3.0"] == state["candidate_sha"]
    monkeypatch.setattr(client, "request", original_request)
    assert p.publish(root, args, client)["complete"]


def test_identity_wrong_owner_or_no_push_rejected(api, monkeypatch):
    client, _ = api
    original_get = client.get
    monkeypatch.setattr(client, "get", lambda path, **kw: {"login": "other", "id": 123} if path == "/user" else original_get(path, **kw))
    with pytest.raises(p.Stop, match="identidad"):
        client.identity()
    monkeypatch.setattr(client, "get", lambda path, **kw: {"full_name": p.REPO, "permissions": {"push": False}} if path == p.PREFIX else original_get(path, **kw))
    with pytest.raises(p.Stop, match="escritura"):
        client.identity()


def test_second_push_url_is_rejected(repository):
    root, client, _, args = repository
    p.git(root, "remote", "set-url", "--add", "--push", "origin", f"https://github.com/{p.REPO}.git")
    p.git(root, "remote", "set-url", "--add", "--push", "origin", "https://github.com/other/other.git")
    with pytest.raises(p.Stop, match="origin"):
        p.prepare(root, args, client)


def test_help_has_no_ci_bypass():
    result = subprocess.run([str(Path(__import__("sys").executable)), str(Path(p.__file__)), "publish", "--help"],
                            check=True, capture_output=True, text=True)
    assert "--timeout" in result.stdout and "--skip-ci" not in result.stdout and "--force" not in result.stdout
