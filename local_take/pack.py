# SPDX-License-Identifier: Apache-2.0
"""The engine and the model: where they are, what they must be, and how they are installed."""
import hashlib
import json
import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

GB = 1000 ** 3
HF_CLI = "huggingface_hub==2.8.0"

with open(os.path.join(os.path.dirname(__file__), "pack.json"), encoding="utf-8") as _handle:
    PACK = json.load(_handle)


class PackError(Exception):
    """The engine or the model is missing, wrong or could not be installed."""


class Places:
    """The folders local-take uses. Each can be set with an environment variable."""

    def __init__(self, env=None):
        env = os.environ if env is None else env
        self.home = os.path.abspath(os.path.expanduser(env.get("LOCAL_TAKE_HOME") or "~/.local-take"))
        self.engine = env.get("LOCAL_TAKE_ENGINE") or os.path.join(
            self.home, "engine", ".venv", "bin", "ltx-2-mlx")
        self.model = env.get("LOCAL_TAKE_MODEL") or os.path.join(self.home, "model")
        self.takes = os.path.join(self.home, "takes")
        self.lock = os.path.join(self.home, "lock")

    def environment(self):
        """The variables that give another process the same folders."""
        return {"LOCAL_TAKE_HOME": self.home, "LOCAL_TAKE_ENGINE": self.engine,
                "LOCAL_TAKE_MODEL": self.model}


def missing(places, pack=PACK):
    """What is not installed, as messages. Sizes are compared; checksums are verify()'s work."""
    problems = []
    if not os.access(places.engine, os.X_OK):
        problems.append("the engine is not installed at %s" % places.engine)
    for name, want in sorted(pack["model"]["files"].items()):
        path = os.path.join(places.model, name)
        if not os.path.isfile(path):
            problems.append("model file %s is missing" % name)
        elif os.path.getsize(path) != want["bytes"]:
            problems.append("model file %s has the wrong size" % name)
    if not shutil.which("ffmpeg"):
        problems.append("ffmpeg is not on PATH")
    return problems


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 22), b""):
            digest.update(block)
    return digest.hexdigest()


def verify(places, pack=PACK):
    """Compare every model file with its pinned sha256."""
    def one(item):
        name, want = item
        try:
            same = _sha256(os.path.join(places.model, name)) == want["sha256"]
        except OSError:
            return {"file": name, "state": "missing"}
        return {"file": name, "state": "ok" if same else "different"}
    with ThreadPoolExecutor(4) as pool:
        files = list(pool.map(one, sorted(pack["model"]["files"].items())))
    errors = [{"message": "model file %s is %s" % (f["file"], f["state"])}
              for f in files if f["state"] != "ok"]
    return {"format": "video-take/1", "kind": "verify", "exit": 2 if errors else 0,
            "revision": pack["model"]["revision"], "files": files, "errors": errors}


def setup(places, floor, say, pack=PACK, run=subprocess.run):
    """Install the pinned engine and model from their own sources, then verify the model."""
    engine, model = pack["engine"], pack["model"]
    for tool in ("git", "uv", "uvx", "ffmpeg"):
        if not shutil.which(tool):
            raise PackError("%s is not on PATH; setup needs git, uv and ffmpeg" % tool)
    os.makedirs(places.home, exist_ok=True)
    have = sum(os.path.getsize(p) for p in (os.path.join(places.model, n) for n in model["files"])
               if os.path.isfile(p))
    need = sum(f["bytes"] for f in model["files"].values()) - have + 2 * GB + floor
    free = shutil.disk_usage(places.home).free
    if free < need:
        raise PackError("setup needs %.1f GB of free disk and there is %.1f GB" % (need / GB, free / GB))

    def step(what, *argv, **options):
        say(what)
        try:
            run(argv, check=True, **options)
        except (OSError, subprocess.CalledProcessError) as exc:
            raise PackError("%s failed: %s" % (what, exc))
    folder = os.path.join(places.home, "engine")
    if not os.path.isdir(os.path.join(folder, ".git")):
        step("fetching the engine", "git", "clone", "--quiet", engine["repository"], folder)
    step("selecting the engine commit", "git", "-C", folder, "checkout", "--quiet", engine["commit"])
    step("installing the engine", "uv", "sync", "--frozen", "--quiet", cwd=folder)
    step("downloading the model", "uvx", "--from", HF_CLI, "hf", "download", model["repository"],
         *sorted(model["files"]), "--revision", model["revision"], "--local-dir", places.model,
         env=dict(os.environ, HF_HUB_DISABLE_TELEMETRY="1"))
    say("verifying the model")
    return verify(places, pack)
