# SPDX-License-Identifier: Apache-2.0
"""Takes with a stand-in engine that is a real process: what starts, what is refused, what is stopped."""
import json
import os
import signal
import subprocess
import sys
import threading
import time
import unittest
from unittest import mock

from local_take.pack import GB, verify
from local_take.take import (FLOOR, PYTHON_SETTINGS, START_DISK, START_MEMORY, WORKER, TakeError,
                             request)
from fixtures import ROOT, studio

SMALL = dict(width=256, height=256, frames=9)


def alive(pid):
    out = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], stdout=subprocess.PIPE).stdout
    return bool(out.strip()) and not out.strip().startswith(b"Z")


class TakeTest(unittest.TestCase):

    def make(self, s, prompt="a garden", **options):
        return s.work(s.create(request(prompt, **dict(SMALL, **options)))["id"])

    def engine_ran(self, s, take):
        return os.path.exists(os.path.join(s.places.takes, take["id"], "argv.json"))

    def messages(self, take):
        return [e["message"] for e in take["errors"]]

    def test_a_take_that_fits_gives_a_clip_and_stills(self):
        s = studio(self, {}, {"disk_free": 60 * GB, "swap_used": 3 * GB}, {})
        take = self.make(s, seed=7)
        self.assertEqual((take["state"], take["exit"], take["errors"]), ("done", 0, []))
        self.assertGreater(os.path.getsize(take["clip"]), 0)
        self.assertGreater(os.path.getsize(take["stills"]), 0)
        self.assertEqual(s.status(), take)
        with open(os.path.join(os.path.dirname(take["clip"]), "argv.json")) as handle:
            argv = json.load(handle)
        self.assertIn("--low-ram", argv)
        self.assertEqual(argv[argv.index("--seed") + 1], "7")

    def test_the_lowest_disk_and_highest_swap_are_kept(self):
        s = studio(self, {}, {"disk_free": 60 * GB, "swap_used": 3 * GB}, {})
        take = s.create(request("slow", **SMALL))
        timer = threading.Timer(0.6, s.stop, [take["id"]])
        timer.start()
        take = s.work(take["id"])
        timer.join()
        self.assertEqual((take["lowest_disk_free"], take["highest_swap_used"]), (60 * GB, 3 * GB))

    def test_too_little_disk_or_memory_starts_nothing(self):
        for reading, what in (({"disk_free": START_DISK - 1}, "free disk"),
                              ({"memory_available": START_MEMORY - 1}, "available memory")):
            with self.subTest(what=what):
                s = studio(self, reading)
                self.assertEqual(s.check()["exit"], 1)
                take = self.make(s)
                self.assertEqual((take["state"], take["exit"]), ("refused", 2))
                self.assertIn(what, self.messages(take)[0])
                self.assertFalse(self.engine_ran(s, take))

    def test_disk_below_the_floor_stops_the_engine_and_its_child(self):
        s = studio(self, *([{}] * 12 + [{"disk_free": FLOOR - 1}]))
        take = self.make(s, "slow")
        self.assertEqual((take["state"], take["exit"], take["clip"]), ("stopped", 2, None))
        self.assertIn("free disk fell", self.messages(take)[0])
        with open(os.path.join(s.places.takes, take["id"], "pids")) as handle:
            pids = [int(p) for p in handle.read().split()]
        self.assertEqual(len(pids), 2)
        deadline = time.monotonic() + 5
        while any(map(alive, pids)) and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertEqual([alive(p) for p in pids], [False, False])
        self.assertFalse(s.busy())

    def test_a_request_to_quit_stops_the_engine_too(self):
        s = studio(self)
        code = ("import sys; sys.path[:0] = %r; import fixtures; from local_take import cli, take\n"
                "from local_take.pack import Places\n"
                "s = take.Studio(Places(), fixtures.Machine(), %r, poll=0.05)\n"
                "sys.exit(cli.main(['make', '--size', '256x256', '--frames', '9', 'slow'], s))"
                % ([ROOT, os.path.join(ROOT, "tests")], s.pack))
        maker = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.DEVNULL,
                                 env=dict(os.environ, **s.places.environment()))
        self.addCleanup(maker.kill)
        deadline, pids = time.monotonic() + 20, []
        while len(pids) < 2 and time.monotonic() < deadline:
            time.sleep(0.05)
            try:
                with open(os.path.join(s.places.takes, s.status()["id"], "pids")) as handle:
                    pids = [int(p) for p in handle.read().split()]
            except (OSError, TakeError):
                pass
        self.assertEqual(len(pids), 2)
        maker.terminate()
        self.assertEqual(maker.wait(20), 128 + signal.SIGTERM)
        deadline = time.monotonic() + 5
        while any(map(alive, pids)) and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertEqual([alive(p) for p in pids], [False, False])
        self.assertEqual(self.messages(s.status()), ["the take was interrupted"])

    def test_a_second_take_is_refused_while_one_runs(self):
        s = studio(self)
        first = s.create(request("slow", **SMALL))
        worker = threading.Thread(target=s.work, args=[first["id"]])
        worker.start()
        try:
            while s.status(first["id"])["state"] != "running":
                time.sleep(0.01)
            second = self.make(s)
            self.assertEqual(self.messages(second), ["another take is running"])
            self.assertFalse(self.engine_ran(s, second))
            self.assertEqual(s.check()["exit"], 1)
        finally:
            s.stop(first["id"])
            worker.join()
        self.assertEqual(self.messages(s.status(first["id"])), ["stopped on request"])
        self.assertEqual(self.make(s)["state"], "done")

    def test_the_engine_does_not_inherit_this_pythons_settings(self):
        # The engine runs on its own Python version; another version's path stops it at once.
        with mock.patch.dict(os.environ, {"PYTHONPATH": "/other/python", "VIRTUAL_ENV": "/venv"}):
            take = self.make(studio(self))
        with open(os.path.join(os.path.dirname(take["clip"]), "env.json")) as handle:
            env = json.load(handle)
        self.assertEqual([k for k in PYTHON_SETTINGS if k in env and k != "__PYVENV_LAUNCHER__"], [])
        self.assertEqual(env["HF_HUB_OFFLINE"], "1")

    @unittest.skipUnless(sys.platform == "darwin", "the background worker reads this Mac")
    def test_start_returns_at_once_and_leaves_no_python_path_behind(self):
        s = studio(self)
        with mock.patch("local_take.take.WORKER", WORKER.replace(
                "from local_take.cli import main;",
                "import local_take.pack as p, local_take.cli as c; p.PACK.update(%r); "
                "c.PACK = p.PACK; main = c.main;" % s.pack)):
            began = time.monotonic()
            take = s.start(request("slow", **SMALL))
            self.assertLess(time.monotonic() - began, 10)
            if take["state"] == "refused":
                self.skipTest("this Mac has no room now: %s" % self.messages(take))
            try:
                self.assertEqual(take["state"], "running", take["errors"])
                second = s.start(request("x", **SMALL))
                self.assertEqual(self.messages(second), ["another take is running"])
            finally:
                s.stop(take["id"])
                deadline = time.monotonic() + 20
                while s.status(take["id"])["state"] == "running" and time.monotonic() < deadline:
                    time.sleep(0.05)
        self.assertEqual(self.messages(s.status(take["id"])), ["stopped on request"])
        with open(os.path.join(s.places.takes, take["id"], "env.json")) as handle:
            self.assertNotIn("PYTHONPATH", json.load(handle))

    def test_an_engine_that_fails_or_makes_no_clip_is_a_failure(self):
        for prompt in ("fail", "empty"):
            with self.subTest(prompt=prompt):
                take = self.make(studio(self), prompt)
                self.assertEqual((take["state"], take["exit"], take["clip"]), ("failed", 2, None))

    def test_a_take_whose_worker_died_is_not_reported_as_running(self):
        s = studio(self)
        take = s.create(request("slow", **SMALL))
        take["state"] = "running"
        s._save(take)
        self.assertEqual(self.messages(s.status(take["id"])), ["the take was interrupted"])

    def test_a_missing_or_changed_model_starts_nothing(self):
        s = studio(self)
        path = os.path.join(s.places.model, "weights")
        with open(path, "wb") as handle:
            handle.write(b"WEIGHTS")
        result = verify(s.places, s.pack)
        self.assertEqual((result["exit"], result["files"][0]["state"]), (2, "different"))
        os.remove(path)
        self.assertEqual(verify(s.places, s.pack)["files"][0]["state"], "missing")
        self.assertEqual(self.make(s)["state"], "refused")

    def test_a_prompt_is_one_argument_even_when_it_looks_like_an_option(self):
        s = studio(self)
        take = self.make(s, "--model /elsewhere; $(id)")
        with open(os.path.join(os.path.dirname(take["clip"]), "argv.json")) as handle:
            self.assertIn("--prompt=--model /elsewhere; $(id)", json.load(handle))

    def test_requests_that_cannot_be_used(self):
        for bad in (dict(prompt=" "), dict(prompt=3), dict(width=700), dict(height=1984),
                    dict(width=True), dict(frames=48), dict(frames=249), dict(seed=-1),
                    dict(seed=1.5), dict(image="/no/such/file.png")):
            with self.subTest(bad=bad), self.assertRaises(TakeError):
                request(**dict(dict(prompt="x"), **bad))

    def test_an_id_cannot_leave_the_takes_folder(self):
        s = studio(self)
        for ident in ("../x", "/etc", "20260101-000000-abcd/..", 5):
            with self.subTest(ident=ident), self.assertRaises(TakeError):
                s.status(ident)


if __name__ == "__main__":
    unittest.main()
