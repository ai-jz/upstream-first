"""Run the refresh's steps against a small project on disk, with a fake `claude` that does what a test tells it."""

import datetime
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/refresh-pages/refresh_pages.py"
PAGE = "plugins/upstream-first/skills/contribute-upstream/references/demo.md"
RULE = "Every commit needs a sign-off."
TODAY = datetime.datetime.now(datetime.timezone.utc).date()
FAKE_CLAUDE = """#!/bin/sh
eval "$FAKE_EDIT"
printf '%s' "$FAKE_ANSWER"
"""


def days_ago(days):
    return TODAY - datetime.timedelta(days=days)


def answer(**result):
    return json.dumps({"is_error": False, "structured_output": result})


class RefreshPages(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.env = {
            **os.environ, "PATH": f"{self.root}:{os.environ['PATH']}", "GITHUB_OUTPUT": "",
            "GIT_CONFIG_GLOBAL": str(self.root / "gitconfig"), "GIT_CONFIG_COUNT": "0",
        }
        # Let the project on disk answer for GitHub, also when git fetches its files later.
        (self.root / "gitconfig").write_text(
            f'[url "file://{self.root}/"]\n insteadOf = https://github.com/\n[protocol "file"]\n allow = always\n'
        )
        for role in ("AUTHOR", "COMMITTER"):
            self.env.update({f"GIT_{role}_NAME": "test", f"GIT_{role}_EMAIL": "test@example.com"})
        claude = self.root / "claude"
        claude.write_text(FAKE_CLAUDE)
        claude.chmod(0o755)
        self.project, self.here = self.root / "acme/demo", self.root / "here"
        self.commit(self.project, {"CONTRIBUTING.md": "Be kind.\n", "src.py": "1\n"}, days_ago(60))
        self.git(self.project, "config", "uploadpack.allowFilter", "true")

    def git(self, folder, *args, **env):
        subprocess.run(["git", *args], cwd=folder, env={**self.env, **env}, check=True, capture_output=True)

    def commit(self, folder, files, date):
        if not folder.exists():
            folder.mkdir(parents=True)
            self.git(folder, "init", "--quiet", "--initial-branch=main")
        for name, text in files.items():
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_text(text)
        self.git(folder, "add", ".")
        self.git(folder, "commit", "--quiet", "-m", "x", GIT_COMMITTER_DATE=f"{date}T12:00:00Z")

    def page(self, checked, link="blob/main/CONTRIBUTING.md"):
        text = f"[Rules](https://github.com/acme/demo/{link}). Checked {checked}.\n"
        self.commit(self.here, {PAGE: text, "README.md": "x\n", ".gitignore": "tmp/\n"}, TODAY)

    def step(self, name, fails=False, **env):
        done = subprocess.run(
            [sys.executable, SCRIPT, name], cwd=self.here, env={**self.env, **env}, capture_output=True, text=True
        )
        self.assertEqual(done.returncode != 0, fails, done.stderr)
        return done.stderr if fails else done.stdout

    def proposal(self, name):
        return (self.here / "tmp/refresh-pages/proposal" / name).read_text()

    def test_code_changes_and_old_rules_start_no_agent(self):
        self.commit(self.project, {"src.py": "2\n"}, days_ago(1))
        self.page(days_ago(5))
        self.assertIn("changed=false", self.step("collect"))
        self.assertIn("propose=false", self.step("package"))

    def test_a_rule_merged_after_the_date_counts_although_its_commit_is_older(self):
        self.git(self.project, "switch", "--quiet", "--create", "side")
        self.commit(self.project, {"CONTRIBUTING.md": f"{RULE}\n"}, days_ago(7))
        self.git(self.project, "switch", "--quiet", "main")
        self.git(self.project, "merge", "--quiet", "--no-ff", "side", GIT_COMMITTER_DATE=f"{days_ago(3)}T12:00:00Z")
        self.page(days_ago(5))
        self.assertIn("acme/demo: CONTRIBUTING.md", self.step("collect"))

    def test_a_broken_link_starts_the_agent_and_is_named(self):
        self.page(days_ago(5), link="blob/main/RULES.md")
        out = self.step("collect")
        self.assertIn("acme/demo: RULES.md", out)
        self.assertIn("changed=true", out)
        change = {"page": PAGE, "what": "The link is gone.", "repo": "acme/demo", "path": "RULES.md", "quote": ""}
        update = answer(changes=[change], elsewhere=[])
        self.step("update", FAKE_EDIT=f"echo 'Checked {days_ago(5)}.' > {PAGE}", FAKE_ANSWER=update)
        self.step("review", FAKE_ANSWER=answer(findings=[]))
        self.step("package")
        self.assertIn("`RULES.md` is gone from acme/demo.", self.proposal("body.md"))
        self.assertIn("It would merge this.", self.proposal("body.md"))

    def test_an_old_date_is_renewed(self):
        self.page(days_ago(30))
        self.step("collect")
        self.assertIn("propose=true", self.step("package"))
        self.assertIn(f"Checked {TODAY}.", self.proposal("change.patch"))

    def test_an_edit_is_proposed_with_its_rule_and_its_review(self):
        self.commit(self.project, {"CONTRIBUTING.md": f"Be kind.\n{RULE}\n"}, days_ago(1))
        self.page(days_ago(5))
        self.assertIn("changed=true", self.step("collect"))
        where = {"page": PAGE, "repo": "acme/demo", "path": "CONTRIBUTING.md"}
        real = {"what": "Thanks @someone, see https://github.com/acme/demo/pull/7 and #7.", "quote": RULE, **where}
        made_up = {"what": "Another one.", "quote": "Nobody wrote this.", **where}
        update = answer(changes=[real, made_up], elsewhere=[])
        self.step("update", FAKE_EDIT=f"echo 'Sign off.' >> {PAGE}", FAKE_ANSWER=update)
        finding = {"page": PAGE, "blocking": True, "finding": "Too short."}
        self.step("review", FAKE_ANSWER=answer(findings=[finding]))
        self.assertIn("propose=true", self.step("package"))
        self.assertIn("+Sign off.", self.proposal("change.patch"))
        self.assertIn(f"Checked {TODAY}", self.proposal("change.patch"))
        body = self.proposal("body.md")
        self.assertIn(f"CONTRIBUTING.md): `{RULE}`\n", body)
        self.assertIn("`Nobody wrote this.` **(These words are not in the file.)**", body)
        self.assertIn("It would not merge this", body)
        self.assertIn("Blocking: **demo.md**: Too short.", body)
        for link in ("@someone", "https://github.com/acme/demo/pull", "#7"):
            self.assertNotIn(link, body)

    def test_a_reported_change_without_an_edit_stops_the_run(self):
        self.commit(self.project, {".github/PULL_REQUEST_TEMPLATE/fix.md": f"{RULE}\n"}, days_ago(1))
        self.page(days_ago(30))
        self.assertIn("changed=true", self.step("collect"))
        change = {"page": PAGE, "what": "x", "repo": "acme/demo", "path": "CONTRIBUTING.md", "quote": RULE}
        self.step("update", FAKE_ANSWER=answer(changes=[change], elsewhere=[]))
        self.assertIn("demo.md", self.step("package", fails=True))

    def test_an_edit_outside_the_pages_stops_the_run(self):
        self.commit(self.project, {"CONTRIBUTING.md": f"{RULE}\n"}, days_ago(1))
        self.page(days_ago(5))
        self.step("collect")
        self.step("update", FAKE_EDIT="echo y >> README.md", FAKE_ANSWER=answer(changes=[], elsewhere=[]))
        self.assertIn("README.md", self.step("package", fails=True))


if __name__ == "__main__":
    unittest.main()
