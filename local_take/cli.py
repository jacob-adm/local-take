# SPDX-License-Identifier: Apache-2.0
"""local-take: make a short video clip with a local model, within the machine's limits."""
import argparse
import json
import signal
import sys

from . import __version__
from .machine import Mac
from .pack import GB, PACK, PackError, Places, setup, verify
from .take import FLOOR, Studio, TakeError, request

USAGE = """\
local-take [--json] check
       local-take [--json] make|start [--size WxH] [--frames N] [--seed N] [--image FILE] PROMPT
       local-take [--json] status [ID]
       local-take [--json] stop ID
       local-take [--json] verify
       local-take setup [--accept-license]
       local-take mcp
       local-take --version"""


def _size(text):
    try:
        width, height = (int(part) for part in text.lower().split("x"))
    except ValueError:
        raise argparse.ArgumentTypeError("a size such as 1280x704 is required")
    return width, height


def parser():
    p = argparse.ArgumentParser(
        prog="local-take", usage=USAGE,
        description="Make a short video clip with a local model, within the machine's limits. "
                    "Exits 0 when done, 1 when check finds a take could not start, 2 on an error.")
    p.add_argument("--json", action="store_true", help="print one video-take/1 object")
    p.add_argument("--version", action="version", version="local-take %s" % __version__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="report whether a take could start now")
    for name, what in (("make", "make a clip and wait for it"), ("start", "start a clip and return")):
        s = sub.add_parser(name, help=what)
        s.add_argument("prompt", metavar="PROMPT", help="the shot in words; - reads standard input")
        s.add_argument("--size", type=_size, default=(768, 448), help="default 768x448")
        s.add_argument("--frames", type=int, default=49, help="at 24 a second (default 49)")
        s.add_argument("--seed", type=int, default=1, help="another seed, another take (default 1)")
        s.add_argument("--image", metavar="FILE", help="start from this still")
    sub.add_parser("status", help="show a take").add_argument("id", metavar="ID", nargs="?")
    sub.add_parser("stop", help="stop a running take").add_argument("id", metavar="ID")
    sub.add_parser("verify", help="compare the model files with their pinned checksums")
    sub.add_parser("setup", help="install the engine and the model").add_argument(
        "--accept-license", action="store_true", help="accept the model's license")
    sub.add_parser("mcp", help="serve the tools over stdio")
    return p


def lines(result):
    """A result as TAB-separated text."""
    if result["kind"] == "verify":
        return ["%s\t%s" % (f["state"], f["file"]) for f in result["files"]]
    if result["kind"] == "check":
        m = result["machine"]
        return [] if m is None else ["%s\t%.1f GB" % (k, m[k] / GB) for k in sorted(m)]
    shown = [(k, result[k]) for k in ("id", "state", "clip", "stills", "elapsed_s")]
    return ["%s\t%s" % (k, v) for k, v in shown if v is not None]


def _setup(args, places, out, err):
    model = PACK["model"]
    size = sum(f["bytes"] for f in model["files"].values()) / GB
    out.write("engine\t%s\t%s\nmodel\t%s\t%.1f GB\nlicense\t%s\t%s\n" % (
        PACK["engine"]["repository"], PACK["engine"]["license"], model["name"], size,
        model["license"], model["license_url"]))
    if not args.accept_license:
        err.write("local-take: read the model's license, then run setup --accept-license\n")
        return 2
    try:
        result = setup(places, FLOOR, lambda text: err.write("local-take: %s\n" % text))
    except PackError as exc:
        err.write("local-take: %s\n" % exc)
        return 2
    for error in result["errors"]:
        err.write("local-take: %s\n" % error["message"])
    return result["exit"]


def _quit(number, frame):
    sys.exit(128 + number)


def _end_with_the_engine():
    """Let a request to quit run the cleanup that stops the engine, instead of leaving it alone."""
    for name in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(name, _quit)


def main(argv=None, studio=None, out=None, err=None):
    argv = sys.argv[1:] if argv is None else argv
    out, err = out or sys.stdout, err or sys.stderr
    if studio is None:
        studio = Studio(Places(), Mac(), PACK)
    if len(argv) == 2 and argv[0] == "_work":  # the background half of start
        _end_with_the_engine()
        return studio.work(argv[1])["exit"]
    args = parser().parse_args(argv)
    if args.command == "mcp":
        from . import mcp
        return mcp.serve(sys.stdin, out, studio)
    if args.command == "setup":
        return _setup(args, studio.places, out, err)
    try:
        if args.command == "check":
            result = studio.check()
        elif args.command == "verify":
            result = verify(studio.places, studio.pack)
        elif args.command == "status":
            result = studio.status(args.id)
        elif args.command == "stop":
            result = studio.stop(args.id)
        else:
            prompt = sys.stdin.read() if args.prompt == "-" else args.prompt
            asked = request(prompt, args.size[0], args.size[1], args.frames, args.seed, args.image)
            if args.command == "start":
                result = studio.start(asked)
            else:
                _end_with_the_engine()
                result = studio.work(studio.create(asked)["id"])
    except TakeError as exc:
        result = {"format": "video-take/1", "kind": "error", "exit": 2,
                  "errors": [{"message": str(exc)}]}
    if args.json:
        json.dump(result, out, indent=2)
        out.write("\n")
    else:
        if result["kind"] != "error":
            out.write("".join(line + "\n" for line in lines(result)))
        for error in result["errors"]:
            err.write("local-take: %s\n" % error["message"])
    return result["exit"] or 0


def run():
    sys.exit(main())
