# SPDX-License-Identifier: Apache-2.0
"""The lists and figures in the documentation are what the code accepts and does."""
import os
import re
import unittest

from local_take import __version__, mcp
from local_take.cli import USAGE, parser
from local_take.pack import GB, PACK
from local_take.take import FLOOR, START_DISK, START_MEMORY
from fixtures import ROOT

OWN = "https://github.com/jacob-adm/local-take/blob/main/"
PAGES = ("README.md", "CONTRIBUTING.md", "SECURITY.md", "docs/AGENTS.md", "docs/commands.md",
         "docs/examples.md", "docs/limitations-and-security.md", "docs/other-tools.md")


def page(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as handle:
        return handle.read()


class DocsTest(unittest.TestCase):

    def test_usage_is_the_synopsis(self):
        synopsis = "\n".join(line.strip() for line in USAGE.splitlines()) + "\n"
        for name in ("README.md", "docs/commands.md"):
            self.assertIn("```\n%s```" % synopsis, page(name))

    def test_limits_are_the_ones_in_the_code(self):
        readme = " ".join(page("README.md").split())
        self.assertIn("%d GB of available memory and %d GB of free disk" % (
            START_MEMORY / GB, START_DISK / GB), readme)
        self.assertIn("Below %d GB of free disk" % (FLOOR / GB), readme)
        size = sum(f["bytes"] for f in PACK["model"]["files"].values())
        self.assertIn("downloads %.1f GB" % (size / GB), readme)
        self.assertIn("About %d GB" % -(-(size + 2 * GB + FLOOR) // GB), readme)

    def test_defaults_and_tools_are_in_commands(self):
        text = page("docs/commands.md")
        args = parser().parse_args(["make", "x"])
        for option, value in (("size", "%dx%d" % args.size), ("frames", args.frames), ("seed", args.seed)):
            self.assertIn("| `--%s` | %s |" % (option, value), text)
        for tool in mcp.TOOLS:
            self.assertIn("`%s`" % tool["name"], text)
            for name in tool["inputSchema"]["properties"]:
                self.assertIn("`%s`" % name, text)

    def test_error_messages_in_commands_are_in_the_code(self):
        table = page("docs/commands.md").split("## Errors")[1].split("## Folders")[0]
        code = page("local_take/take.py") + page("local_take/pack.py")
        messages = re.findall(r"^\| `([^`]+)` \|", table, re.M)
        self.assertTrue(messages)
        for message in messages:
            for part in re.split(r"\b(?:N|M|NAME|PATH)\b(?: GB)?(?: of free disk)?", message):
                self.assertIn(part.strip(" ,"), code, message)

    def test_versions_agree(self):
        self.assertIn('version = "%s"' % __version__, page("pyproject.toml"))

    def test_pictures_in_the_readme_are_in_the_repository(self):
        base = "https://raw.githubusercontent.com/jacob-adm/local-take/main/"
        pictures = re.findall(r'<img src="([^"]+)"', page("README.md"))
        self.assertTrue(pictures)
        for url in pictures:
            self.assertTrue(url.startswith(base), url)
            self.assertTrue(os.path.isfile(os.path.join(ROOT, url[len(base):])), url)

    def test_links_point_at_files_that_exist(self):
        for name in PAGES:
            for target in re.findall(r"\]\(([^)#]+)", page(name)):
                if target.startswith(OWN):
                    path = os.path.join(ROOT, target[len(OWN):])
                elif target.startswith("https://"):
                    continue
                else:
                    path = os.path.join(ROOT, os.path.dirname(name), target)
                self.assertTrue(os.path.isfile(path), "%s links to %s" % (name, target))


if __name__ == "__main__":
    unittest.main()
