# SPDX-License-Identifier: Apache-2.0
"""A studio with a stand-in engine, a small model and readings the test sets."""
import hashlib
import os
import shutil
import stat
import sys
import tempfile

from local_take.pack import GB, Places
from local_take.take import Studio

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# A real program, started the way the engine is: it records its arguments, then does what the
# prompt says. "slow" also starts a child, to show that a stop reaches both.
ENGINE = r'''#!%s
import json, os, subprocess, sys, time
argv = sys.argv[1:]
clip = argv[argv.index("--output") + 1]
folder = os.path.dirname(clip)
json.dump(dict(os.environ), open(os.path.join(folder, "env.json"), "w"))
prompt = next(a for a in argv if a.startswith("--prompt="))[9:]
json.dump(argv, open(os.path.join(folder, "argv.json"), "w"))
if prompt == "slow":
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    open(os.path.join(folder, "pids"), "w").write("%%d %%d" %% (os.getpid(), child.pid))
    time.sleep(60)
if prompt == "fail":
    print("out of memory"); sys.exit(3)
if prompt != "empty":
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=256x256:rate=24",
                    "-frames:v", argv[argv.index("--frames") + 1], clip], check=True)
'''

PLENTY = {"disk_free": 100 * GB, "memory_available": 30 * GB, "swap_used": 1 * GB}


class Machine:
    """Readings in the order given; the last one repeats."""

    def __init__(self, *readings):
        self.readings = [dict(PLENTY, **r) for r in readings] or [dict(PLENTY)]

    def read(self, folder):
        return self.readings.pop(0) if len(self.readings) > 1 else self.readings[0]


def studio(case, *readings):
    home = tempfile.mkdtemp(prefix="local-take-test-")
    case.addCleanup(shutil.rmtree, home, True)
    env = {"LOCAL_TAKE_HOME": home, "LOCAL_TAKE_ENGINE": os.path.join(home, "fake-engine"),
           "LOCAL_TAKE_MODEL": os.path.join(home, "model")}
    with open(env["LOCAL_TAKE_ENGINE"], "w") as handle:
        handle.write(ENGINE % sys.executable)
    os.chmod(env["LOCAL_TAKE_ENGINE"], stat.S_IRWXU)
    os.mkdir(env["LOCAL_TAKE_MODEL"])
    with open(os.path.join(env["LOCAL_TAKE_MODEL"], "weights"), "wb") as handle:
        handle.write(b"weights")
    pack = {"model": {"revision": "r1", "files": {
        "weights": {"bytes": 7, "sha256": hashlib.sha256(b"weights").hexdigest()}}}}
    return Studio(Places(env), Machine(*readings), pack, poll=0.05)
