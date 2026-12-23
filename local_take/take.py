# SPDX-License-Identifier: Apache-2.0
"""One take: check that it fits, run the engine, watch the disk, and record what happened."""
import datetime
import fcntl
import json
import os
import re
import secrets
import signal
import subprocess
import sys
import time

from .machine import MachineError
from .pack import GB, missing

FORMAT = "video-take/1"
FPS = 24
FLOOR = 5 * GB          # a running take is stopped when free disk falls below this
START_DISK = 10 * GB    # a take is not started with less free disk than this
START_MEMORY = 16 * GB  # nor with less available memory than this
IDENT = re.compile(r"\d{8}-\d{6}-[0-9a-f]{4}\Z")
MAX_PROMPT = 8000
PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKER = ("import sys; sys.path.insert(0, sys.argv[1]); from local_take.cli import main; "
          "sys.exit(main(['_work', sys.argv[2]]))")
# Settings of the Python that runs local-take. The engine has its own Python, which they break.
PYTHON_SETTINGS = ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "__PYVENV_LAUNCHER__")


class TakeError(Exception):
    """A request that cannot be used."""


def _whole(value):
    return isinstance(value, int) and not isinstance(value, bool)


def request(prompt, width=768, height=448, frames=49, seed=1, image=None):
    """The checked request for one take."""
    if not isinstance(prompt, str) or not prompt.strip():
        raise TakeError("prompt: text is required")
    if len(prompt) > MAX_PROMPT or "\0" in prompt:
        raise TakeError("prompt: at most %d characters of text are allowed" % MAX_PROMPT)
    for name, value in (("width", width), ("height", height)):
        if not _whole(value) or not 256 <= value <= 1920 or value % 64:
            raise TakeError("%s: a multiple of 64 from 256 to 1920 is required" % name)
    if not _whole(frames) or not 9 <= frames <= 241 or frames % 8 != 1:
        raise TakeError("frames: a multiple of 8 plus 1, from 9 to 241, is required")
    if not _whole(seed) or not 0 <= seed < 2 ** 31:
        raise TakeError("seed: a whole number from 0 to 2147483647 is required")
    if image is not None:
        if not isinstance(image, str) or not image or "\0" in image:
            raise TakeError("image: a path is required")
        image = os.path.abspath(os.path.expanduser(image))
        if not os.path.isfile(image):
            raise TakeError("image: no such file")
    return {"prompt": prompt.strip(), "width": width, "height": height, "frames": frames,
            "seconds": round(frames / FPS, 2), "seed": seed, "image": image}


class Studio:
    """Takes in one set of folders, on one machine."""

    def __init__(self, places, machine, pack, poll=2.0, clock=time.time):
        self.places, self.machine, self.pack = places, machine, pack
        self.poll, self.clock = poll, clock
        os.makedirs(places.takes, mode=0o700, exist_ok=True)

    # The lock is held by the worker and inherited by the engine, so it is released only when
    # both are gone, however they ended.
    def _lock(self):
        handle = open(self.places.lock, "a")
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            handle.close()
            return None
        return handle

    def busy(self):
        handle = self._lock()
        if handle is None:
            return True
        handle.close()
        return False

    def _blockers(self, reading, busy):
        reasons = missing(self.places, self.pack)
        if busy:
            reasons.append("another take is running")
        for key, need, what in (("disk_free", START_DISK, "free disk"),
                                ("memory_available", START_MEMORY, "available memory")):
            if reading[key] < need:
                reasons.append("%.1f GB of %s is needed to start and there is %.1f GB" % (
                    need / GB, what, reading[key] / GB))
        return reasons

    def check(self):
        """Whether a take could start now."""
        result = {"format": FORMAT, "kind": "check", "exit": 0, "machine": None, "errors": []}
        try:
            result["machine"] = self.machine.read(self.places.home)
            reasons = self._blockers(result["machine"], self.busy())
        except MachineError as exc:
            result.update(exit=2, errors=[{"message": str(exc)}])
            return result
        if reasons:
            result.update(exit=1, errors=[{"message": r} for r in reasons])
        return result

    def _folder(self, ident):
        if not isinstance(ident, str) or not IDENT.match(ident):
            raise TakeError("id: not the id of a take")
        return os.path.join(self.places.takes, ident)

    def _save(self, take):
        path = os.path.join(self._folder(take["id"]), "take.json")
        with open(path + ".new", "w", encoding="utf-8") as handle:
            json.dump(take, handle, indent=2)
            handle.write("\n")
        os.replace(path + ".new", path)

    def create(self, asked):
        """Record a new take that has not started."""
        now = datetime.datetime.fromtimestamp(self.clock(), datetime.timezone.utc)
        ident = "%s-%s" % (now.strftime("%Y%m%d-%H%M%S"), secrets.token_hex(2))
        os.mkdir(self._folder(ident), 0o700)
        take = {"format": FORMAT, "kind": "take", "id": ident, "state": "starting", "exit": None,
                "created_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "request": asked,
                "clip": None, "stills": None, "elapsed_s": None, "lowest_disk_free": None,
                "highest_swap_used": None, "errors": []}
        self._save(take)
        return take

    def start(self, asked):
        """Start a take in a separate process and return at once."""
        take = self.create(asked)
        with open(os.devnull, "r+b") as null:
            subprocess.Popen([sys.executable, "-c", WORKER, PACKAGE_ROOT, take["id"]],
                             stdin=null, stdout=null, stderr=null, start_new_session=True,
                             env=dict(os.environ, **self.places.environment()))
        deadline = time.monotonic() + 10
        while take["state"] == "starting" and time.monotonic() < deadline:
            time.sleep(0.05)
            take = self._load(take["id"])
        return take

    def _load(self, ident):
        try:
            with open(os.path.join(self._folder(ident), "take.json"), encoding="utf-8") as handle:
                return json.load(handle)
        except (OSError, ValueError):
            raise TakeError("id: no such take")

    def status(self, ident=None):
        """The record of one take, by default the newest."""
        if ident is None:
            names = sorted(n for n in os.listdir(self.places.takes) if IDENT.match(n))
            if not names:
                raise TakeError("id: there are no takes yet")
            ident = names[-1]
        take = self._load(ident)
        if take["state"] == "running" and not self.busy():
            take = self._load(ident)  # it may have ended between the two readings
            if take["state"] == "running":
                self._end(take, "failed", "the take was interrupted")
        return take

    def stop(self, ident):
        """Ask a running take to stop."""
        take = self.status(ident)
        if take["state"] in ("starting", "running"):
            open(os.path.join(self._folder(take["id"]), "stop"), "w").close()
        return take

    def _end(self, take, state, *messages):
        take.update(state=state, exit=0 if state == "done" else 2,
                    errors=[{"message": m} for m in messages])
        self._save(take)
        return take

    def _argv(self, asked, clip):
        argv = [self.places.engine, "generate", "--distilled", "--low-ram",
                "--model", self.places.model, "--prompt=" + asked["prompt"],
                "--width", str(asked["width"]), "--height", str(asked["height"]),
                "--frames", str(asked["frames"]), "--frame-rate", str(FPS),
                "--seed", str(asked["seed"]), "--output", clip]
        if asked["image"]:
            argv += ["--image", asked["image"], "0", "1.0"]
        return argv

    def work(self, ident):
        """Run a recorded take to its end. This is the only place the engine is started."""
        take = self._load(ident)
        if take["state"] != "starting":
            raise TakeError("id: the take has already started")
        lock = self._lock()
        try:
            try:
                reading = self.machine.read(self.places.home)
            except MachineError as exc:
                return self._end(take, "refused", str(exc))
            reasons = self._blockers(reading, lock is None)
            if reasons:
                return self._end(take, "refused", *reasons)
            return self._run(take, reading, lock)
        finally:
            if lock is not None:
                lock.close()

    def _run(self, take, reading, lock):
        folder = self._folder(take["id"])
        clip, began, reason = os.path.join(folder, "clip.mp4"), time.monotonic(), None
        take.update(state="running", lowest_disk_free=reading["disk_free"],
                    highest_swap_used=reading["swap_used"])
        env = {k: v for k, v in os.environ.items() if k not in PYTHON_SETTINGS}
        env.update(HF_HUB_OFFLINE="1", LTX2_COMPUTE_DTYPE="float16")
        with open(os.path.join(folder, "engine.log"), "wb") as log:
            try:
                engine = subprocess.Popen(self._argv(take["request"], clip), stdin=subprocess.DEVNULL,
                                          stdout=log, stderr=log, env=env, start_new_session=True,
                                          pass_fds=(lock.fileno(),))
            except OSError as exc:
                return self._end(take, "failed", "the engine could not be started: %s" % exc.strerror)
            try:
                self._save(take)
                while reason is None:
                    try:
                        engine.wait(self.poll)
                        break
                    except subprocess.TimeoutExpired:
                        reason = self._watch(take, folder, began)
            finally:
                self._kill(engine)
        take["elapsed_s"] = round(time.monotonic() - began, 1)
        if reason:
            return self._end(take, "stopped", reason)
        if engine.returncode or not os.path.isfile(clip) or not os.path.getsize(clip):
            return self._end(take, "failed", "the engine exited %d; see %s" % (
                engine.returncode, os.path.join(folder, "engine.log")))
        take["clip"] = clip
        stills = os.path.join(folder, "stills.png")
        error = self._stills(clip, stills, take["request"]["frames"])
        if error:
            return self._end(take, "failed", error)
        take["stills"] = stills
        return self._end(take, "done")

    def _watch(self, take, folder, began):
        """Record one reading; the reason to stop, or None."""
        if os.path.exists(os.path.join(folder, "stop")):
            return "stopped on request"
        try:
            reading = self.machine.read(self.places.home)
        except MachineError as exc:
            return "stopped because the machine could not be read: %s" % exc
        take["lowest_disk_free"] = min(take["lowest_disk_free"], reading["disk_free"])
        take["highest_swap_used"] = max(take["highest_swap_used"], reading["swap_used"])
        take["elapsed_s"] = round(time.monotonic() - began, 1)
        self._save(take)
        if reading["disk_free"] < FLOOR:
            return "stopped because free disk fell to %.1f GB, below the %.1f GB floor" % (
                reading["disk_free"] / GB, FLOOR / GB)
        return None

    @staticmethod
    def _kill(engine):
        """End the engine and anything it started; nothing else shares its process group."""
        for sign, wait in ((signal.SIGTERM, 10), (signal.SIGKILL, 10)):
            try:
                os.killpg(engine.pid, sign)
            except (ProcessLookupError, PermissionError):
                break
            try:
                engine.wait(wait)
            except subprocess.TimeoutExpired:
                continue
        engine.wait()

    @staticmethod
    def _stills(clip, stills, frames):
        """Eight stills spread over the clip in one image; an error message, or None."""
        step = max(1, -(-frames // 8))
        argv = ["ffmpeg", "-v", "error", "-nostdin", "-y", "-i", clip, "-frames:v", "1", "-vf",
                "select='not(mod(n,%d))',scale=640:-2,tile=2x4" % step, stills]
        try:
            subprocess.run(argv, check=True, timeout=120, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError):
            return "the clip was made but its stills could not be read from it"
        return None
