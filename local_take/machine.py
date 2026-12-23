# SPDX-License-Identifier: Apache-2.0
"""What the machine has left: free disk, available memory and swap in use, in bytes."""
import re
import shutil
import subprocess
import sys


class MachineError(Exception):
    """A reading that could not be taken."""


def _output(*argv):
    try:
        return subprocess.run(argv, check=True, timeout=10, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE).stdout.decode("ascii", "replace")
    except (OSError, subprocess.SubprocessError) as exc:
        raise MachineError("%s could not be read: %s" % (argv[0], type(exc).__name__))


def available_memory(text):
    """Bytes a new program can use without swapping, from the output of vm_stat."""
    size = re.search(r"page size of (\d+) bytes", text)
    pages = dict(re.findall(r"^Pages ([a-z ]+):\s+(\d+)\.", text, re.M))
    try:
        return int(size.group(1)) * sum(int(pages[k]) for k in ("free", "inactive", "speculative"))
    except (AttributeError, KeyError):
        raise MachineError("vm_stat printed something unexpected")


def swap_used(text):
    """Bytes of swap in use, from the output of sysctl -n vm.swapusage."""
    found = re.search(r"used = ([\d.]+)M", text)
    if not found:
        raise MachineError("vm.swapusage printed something unexpected")
    return int(float(found.group(1)) * 1024 * 1024)


class Mac:
    """Readings from the Mac this runs on."""

    def read(self, folder):
        if sys.platform != "darwin":
            raise MachineError("local-take needs macOS on Apple silicon")
        try:
            disk = shutil.disk_usage(folder).free
        except OSError as exc:
            raise MachineError("free disk could not be read: %s" % exc.strerror)
        return {"disk_free": disk,
                "memory_available": available_memory(_output("/usr/bin/vm_stat")),
                "swap_used": swap_used(_output("/usr/sbin/sysctl", "-n", "vm.swapusage"))}
