"""Read a bounded collection of documents or files from one immutable Git commit."""

import hashlib
import json
import os
import re
import subprocess
import tempfile
import uuid
from contextlib import contextmanager
from pathlib import Path, PurePosixPath
from urllib.parse import quote, urlsplit


_MAX_FILE = 2 * 1024 * 1024
_MAX_TOTAL = 12 * 1024 * 1024
_DOC_SUFFIXES = {".md", ".markdown", ".rst", ".txt", ".adoc", ".asciidoc", ".org"}
_CODE_SUFFIXES = {
    ".py", ".go", ".rs", ".c", ".cc", ".cpp", ".cs", ".java", ".kt", ".rb",
    ".php", ".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".sh", ".swift",
}
_IGNORED = {".git", "node_modules", "vendor", "__pycache__", "dist", "build", "target"}
_ENTRY = ("__main__", "main", "cli", "app", "server", "program", "index")


def _git(args, cwd=None):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="https")
    try:
        result = subprocess.run(
            ["git", "--no-replace-objects", *args], cwd=cwd, env=env,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120, check=False,
        )
    except FileNotFoundError as err:
        raise ValueError("Git must be installed to read a Git source") from err
    except subprocess.TimeoutExpired as err:
        raise ValueError("Timed out reading the Git source") from err
    if result.returncode:
        message = result.stderr.decode("utf-8", "replace").strip()
        raise ValueError("Git source error: " + (message or "command failed"))
    return result.stdout


def _local_path(value, base):
    path = (base / Path(value).expanduser()).resolve()
    if not path.is_dir():
        raise ValueError(f"Source directory does not exist: {path}")
    return path


def _github_url(location):
    """Remote fetches accept only a credential-free HTTPS GitHub repository URL."""
    match = re.fullmatch(
        r"https://github\.com/([A-Za-z0-9-]+)/([A-Za-z0-9_.-]+)/?", location,
        flags=re.IGNORECASE,
    )
    if not match:
        raise ValueError("Expected a local directory or https://github.com/OWNER/REPO")
    owner, name = match.groups()
    name = name.removesuffix(".git")
    if not name or name in {".", ".."}:
        raise ValueError("Invalid GitHub repository name")
    return f"https://github.com/{owner}/{name}"


def _browser_url(value):
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("web_url must be an HTTPS repository URL")
    url = urlsplit(value)
    if (url.scheme != "https" or not url.hostname or not url.path.strip("/")
            or url.username is not None or url.password is not None or url.query or url.fragment):
        raise ValueError("web_url must be an HTTPS repository URL without credentials, query or fragment")
    return value.rstrip("/").removesuffix(".git")


def _origin_web_url(repo):
    origin = _git(["config", "--local", "--default", "", "--get", "remote.origin.url"],
                  repo).decode("utf-8", errors="replace").strip()
    scp = re.fullmatch(r"git@github\.com:(.+)", origin, flags=re.IGNORECASE)
    if scp:
        path = "/" + scp.group(1)
    else:
        try:
            url = urlsplit(origin)
            if url.scheme not in {"https", "ssh"} or url.hostname != "github.com":
                return None
            if url.scheme == "ssh" and url.username not in {None, "git"}:
                return None
            path = url.path
        except ValueError:
            return None
    # Construct a new public URL. Never copy userinfo, query or fragment from origin.
    try:
        return _github_url("https://github.com" + path)
    except ValueError:
        return None


def _check_ref(ref):
    if (not isinstance(ref, str) or not ref or ref.startswith(("-", "/")) or
            any(ch.isspace() or ord(ch) < 32 or ch in "~^:?*[\\" for ch in ref) or
            ".." in ref or "@{" in ref):
        raise ValueError(f"Invalid Git ref: {ref!r}")


def _bare_cache(state, url):
    directory = state / "git"
    directory.mkdir(parents=True, exist_ok=True)
    cache = directory / hashlib.sha256(url.encode()).hexdigest()
    if not cache.exists():
        with tempfile.TemporaryDirectory(dir=directory) as temp:
            candidate = Path(temp) / "repo"
            _git(["init", "--quiet", "--bare", str(candidate)])
            try:
                candidate.rename(cache)
            except OSError:
                if not (cache / "HEAD").is_file():
                    raise
    return cache


@contextmanager
def _git_source(location, ref, config_dir, state):
    _check_ref(ref)
    if "://" in location or location.startswith("git@"):
        url = _github_url(location)
        repo = _bare_cache(state, url)
        # Each reader owns its ref; simultaneous fetches cannot replace its selection.
        handle = "refs/wikiledger/" + uuid.uuid4().hex
        _git(["fetch", "--quiet", "--no-tags", "--no-recurse-submodules",
              "--no-write-fetch-head", "--depth=1", url, f"{ref}:{handle}"], repo)
        try:
            commit = _git(["rev-parse", "--verify", handle + "^{commit}"], repo).decode().strip()
            yield repo, commit, url, url.rsplit("/", 1)[-1]
        finally:
            _git(["update-ref", "-d", handle], repo)
    else:
        repo = _local_path(location, config_dir)
        commit = _git(["rev-parse", "--verify", "--end-of-options", ref + "^{commit}"], repo).decode().strip()
        yield repo, commit, _origin_web_url(repo), repo.name.removesuffix(".git")


def _git_files(repo, commit):
    # Only regular files. Git symlinks and submodules aren't source documents.
    entries = {}
    for entry in _git(["ls-tree", "--full-tree", "-rlz", commit], repo).split(b"\0"):
        if entry:
            meta, filename = entry.split(b"\t", 1)
            mode, _, _, size = meta.split()
            if mode in (b"100644", b"100755"):
                try:
                    entries[filename.decode("utf-8")] = int(size)
                except UnicodeDecodeError:
                    continue
    return entries


def _is_doc(p):
    return p.suffix.lower() in _DOC_SUFFIXES or p.name.lower() == "readme"


def _test_name(p):
    name = p.stem.lower()
    return (name in {"test", "tests", "spec", "specs"}
            or name.startswith(("test_", "spec_")) or name.endswith(("_test", "_spec", ".test", ".spec", "tests"))
            or (p.suffix.lower() in {".java", ".cs", ".kt"} and name.endswith("test")))


def _is_test(p):
    return _test_name(p) or any(part.lower() in {"test", "tests", "spec", "__tests__"} for part in p.parts[:-1])


def _visible(p):
    return not any(part.startswith(".") or part in _IGNORED for part in p.parts)


def _choose_git(entries, name="", read=None):
    paths = [PurePosixPath(s) for s, size in entries.items() if 0 < size <= _MAX_FILE and _visible(PurePosixPath(s))]
    paths.sort(key=lambda p: (len(p.parts), str(p).lower(), str(p)))
    readmes = [p for p in paths if _is_doc(p) and p.stem.lower() == "readme"]
    code = [p for p in paths if p.suffix.lower() in _CODE_SUFFIXES]
    tests = [p for p in code if _is_test(p)]
    tests.sort(key=lambda p: not _test_name(p))
    test_paths = set(tests)
    implementation = [p for p in code if p not in test_paths]
    entries_by_name = [
        p for p in implementation if p.stem.lower() in _ENTRY or "bin" in p.parts[:-1]
    ]
    entries_by_name.sort(key=lambda p: _ENTRY.index(p.stem.lower()) if p.stem.lower() in _ENTRY else len(_ENTRY))
    # Many libraries expose their normal usage through a runnable demo.
    examples = [p for p in implementation
                if any(part.lower() in {"example", "examples", "demo", "demos"} for part in p.parts[:-1])]
    examples.sort(key=lambda p: (name.lower() not in p.stem.lower(), "demo" not in p.stem.lower()))
    if not entries_by_name:
        entries_by_name = examples

    # For a package with a declared entry, cite the declaration and its target.
    declared_core = None
    if read and 0 < entries.get("package.json", 0) <= 128 * 1024:
        try:
            package = json.loads(read("package.json"))
        except (ValueError, UnicodeError):
            package = None
        if isinstance(package, dict):
            exports = package.get("exports")
            if isinstance(exports, dict):
                exports = exports.get(".", exports)
            if isinstance(exports, dict):
                exports = exports.get("import") or exports.get("default") or exports.get("require")
            for target in (exports, package.get("main"), package.get("module")):
                if isinstance(target, str) and PurePosixPath(target) in implementation:
                    declared_core = PurePosixPath(target)
                    entries_by_name = [PurePosixPath("package.json")]
                    break
    if not declared_core and read and 0 < entries.get("pyproject.toml", 0) <= 128 * 1024:
        metadata = read("pyproject.toml").decode("utf-8", errors="replace")
        scripts = re.search(r"(?m)^\[project\.scripts\][^\n]*\n([^\[]*)", metadata)
        if scripts:
            # Resolve standard module:function console scripts in flat and src layouts.
            for module in re.findall(r"""=\s*["']([\w.]+):""", scripts[1]):
                base = module.replace(".", "/")
                targets = [PurePosixPath(prefix + base + suffix)
                           for prefix in ("src/", "") for suffix in (".py", "/__init__.py")]
                declared_core = next((p for p in targets if p in implementation), None)
                if declared_core:
                    entries_by_name = [PurePosixPath("pyproject.toml")]
                    break
    selected = []
    for role, candidates in [("readme", readmes), ("entry", entries_by_name)]:
        if candidates:
            selected.append((role, str(candidates[0])))
    used = {p for _, p in selected}
    core = [p for p in implementation if str(p) not in used
            and (p == declared_core or p.stem.lower() not in {"__init__", "setup", "conf", "config", "conftest"})]
    core.sort(key=lambda p: (
        p != declared_core,
        p.stem.lower() != name.lower(),
        p.stem.lower() not in {"core", "engine", "pipeline", "lib", "processor"},
        bool(set(p.parts[:-1]) & {"examples", "demo", "scripts", "docs"}),
    ))
    for role, candidates in [("core", core), ("tests", tests)]:
        if candidates:
            selected.append((role, str(candidates[0])))
    return selected


def _docs_files(root, state):
    files = []
    for directory, subdirs, filenames in os.walk(root):
        current = Path(directory)
        subdirs[:] = [
            name for name in sorted(subdirs)
            if _visible(PurePosixPath(name)) and not (current / name).is_symlink()
            and (current / name) != state
        ]
        for name in sorted(filenames):
            p = current / name
            if _visible(PurePosixPath(name)) and _is_doc(p) and p.is_file() and not p.is_symlink():
                files.append(("readme" if p.stem.lower() == "readme" else "doc",
                              p.relative_to(root).as_posix()))
    return files


def _explicit(selection):
    if not isinstance(selection, dict):
        raise ValueError("source.files must map each role to a path or list of paths")
    files = []
    used = set()
    for role, values in selection.items():
        if not isinstance(role, str) or not role.strip():
            raise ValueError("Each file role needs a name")
        paths = values if isinstance(values, list) else [values]
        for path in paths:
            if (not isinstance(path, str) or not path or "\\" in path or "\x00" in path or
                    any(part in {"", ".", "..", ".git"} for part in path.split("/"))):
                raise ValueError(f"Expected a relative source file path, got {path!r}")
            if path in used:
                raise ValueError(f"Duplicate source file selection: {path}")
            used.add(path)
            files.append((role, path))
    return files


def _read_files(selected, size_of, read, url_for):
    files = []
    digest = hashlib.sha256()
    total = 0
    for role, path in sorted(selected, key=lambda item: item[1]):
        size = size_of(path)
        if size > _MAX_FILE or total + size > _MAX_TOTAL:
            raise ValueError(f"Selected source exceeds size limit: {path}. Narrow source.files.")
        data = read(path)
        total += len(data)
        if len(data) > _MAX_FILE or total > _MAX_TOTAL:
            raise ValueError(f"Selected source exceeds size limit: {path}")
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as err:
            raise ValueError(f"Source file is not UTF-8 text: {path}") from err
        if "\x00" in text:
            raise ValueError(f"Binary source file: {path}")
        for part in (path.encode("utf-8"), data):
            digest.update(len(part).to_bytes(8, "big"))
            digest.update(part)
        files.append({"path": path, "text": text, "role": role, "url": url_for(path)})
    if not files:
        raise ValueError("No eligible source files. Set source.files to select UTF-8 files.")
    return files, digest.hexdigest()


def collect(config: dict, config_dir: Path, state: Path) -> dict:
    source = config.get("source")
    if not isinstance(source, dict):
        raise ValueError("Missing source configuration")
    kind, location = source.get("type"), source.get("location")
    if not isinstance(location, str) or not location.strip():
        raise ValueError("source.location must name a directory or repository")
    selected = _explicit(source["files"]) if "files" in source else None
    config_dir, state = Path(config_dir).resolve(), Path(state).resolve()
    if kind == "git":
        web_url = _browser_url(source.get("web_url"))
        with _git_source(location, source.get("ref", "HEAD"), config_dir, state) as (repo, rev, remote, name):
            web_url = web_url or remote
            entries = _git_files(repo, rev)
            if selected is None:
                selected = _choose_git(entries, name, lambda p: _git(["show", f"{rev}:{p}"], repo))

            def git_size(path):
                if path not in entries:
                    raise ValueError(f"Not a regular file in commit {rev}: {path}")
                return entries[path]

            def blob_url(path):
                return f"{web_url}/blob/{rev}/{quote(path)}" if web_url else None

            files, _ = _read_files(selected, git_size,
                                   lambda path: _git(["show", f"{rev}:{path}"], repo), blob_url)
    elif kind == "docs":
        root = _local_path(location, config_dir)
        name, web_url = root.name, None
        if selected is None:
            selected = _docs_files(root, state)

        def doc_path(path):
            p = (root / path).resolve()
            if not p.is_relative_to(root) or not p.is_file():
                raise ValueError(f"Not a regular file inside the document directory: {path}")
            return p

        files, rev = _read_files(selected, lambda path: doc_path(path).stat().st_size,
                                 lambda path: doc_path(path).read_bytes(), lambda _: None)
    else:
        raise ValueError("source.type must be 'git' or 'docs'")
    return {"kind": kind, "revision": rev, "name": name, "files": files, "web_url": web_url}
