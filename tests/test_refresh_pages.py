"""Run the refresh's steps against a small project on disk, with a fake `claude` that does what a test tells it."""

import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/refresh-pages/refresh_pages.py"
PAGE = "plugins/upstream-first/skills/contribute-upstream/references/demo.md"
RULE = "Every commit needs a sign-off."
WHERE = {"page": PAGE, "repo": "acme/demo", "path": "CONTRIBUTING.md"}
SIGN_OFF = {"what": "Commits now need a sign-off.", "quote": RULE, **WHERE}
NOTE = {"page": PAGE, "blocking": False, "finding": "Could be shorter."}
BLOCKING = {"page": PAGE, "blocking": True, "finding": "Too short."}
TODAY = datetime.datetime.now(datetime.timezone.utc).date()
# In one step, call number $call runs $FAKE_EDIT and answers with that line of $FAKE_ANSWER.
FAKE_CLAUDE = """#!/bin/sh
echo >> "$FAKE_CALLS"
call=$(grep -c '' "$FAKE_CALLS")
eval "$FAKE_EDIT"
printf '%s' "$FAKE_ANSWER" | sed -n "${call}p"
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
            "FAKE_CALLS": str(self.root / "calls"),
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
        self.commit(self.project, {"CONTRIBUTING.md": "Be kind.\nSay hello.\n", "src.py": "1\n"}, days_ago(60))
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
        self.git(folder, "commit", "--quiet", "--allow-empty", "-m", "x", GIT_COMMITTER_DATE=f"{date}T12:00:00Z")

    def page(self, checked, link="blob/main/CONTRIBUTING.md"):
        text = f"[Rules](https://github.com/acme/demo/{link}). Checked {checked}.\n"
        self.commit(self.here, {PAGE: text, "README.md": "x\n", ".gitignore": "tmp/\n"}, TODAY)

    def step(self, name, fails=False, **env):
        (self.root / "calls").write_text("")
        done = subprocess.run(
            [sys.executable, SCRIPT, name], cwd=self.here, env={**self.env, **env}, capture_output=True, text=True
        )
        self.assertEqual(done.returncode != 0, fails, done.stderr)
        return done.stderr if fails else done.stdout

    def proposal(self, name):
        return (self.here / "tmp/refresh-pages/proposal" / name).read_text()

    def edit(self, *changes, elsewhere=(), also=PAGE):
        """A new run up to its first edit, which adds a line to the page for a new rule."""
        shutil.rmtree(self.here, ignore_errors=True)
        self.commit(self.project, {"CONTRIBUTING.md": f"Be kind.\n{RULE}\n", "AGENTS.md": "Read this.\n"}, days_ago(1))
        self.commit(self.here, {also: f"About another project. Checked {days_ago(5)}.\n"}, TODAY)
        self.page(days_ago(5))
        self.step("collect")
        update = answer(changes=changes, elsewhere=elsewhere)
        add = f"for page in {PAGE} {also}; do echo 'Sign off.' >> $page; done"
        self.step("update", FAKE_EDIT=add, FAKE_ANSWER=update)

    def assert_waits(self, reason):
        out = self.step("package")
        self.assertIn("propose=true", out)
        self.assertIn("merge=false", out)
        self.assertIn(f"## Why this waits for a person\n\n- {reason}", self.proposal("body.md"))
        self.assertIn("mark this ready", self.proposal("body.md"))

    def test_code_changes_and_old_rules_start_no_agent(self):
        self.commit(self.project, {"src.py": "2\n"}, days_ago(1))
        self.page(days_ago(5))
        self.assertIn("changed=false", self.step("collect"))
        out = self.step("package")
        self.assertIn("propose=false", out)
        self.assertIn("merge=false", out)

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
        self.assertIn("merge=true", self.step("package"))
        self.assertIn("`RULES.md` is gone from acme/demo.", self.proposal("body.md"))
        self.assertIn("It would merge this.", self.proposal("body.md"))

    def test_an_old_date_is_renewed_and_merged(self):
        self.page(days_ago(30))
        self.step("collect")
        out = self.step("package")
        self.assertIn("propose=true", out)
        self.assertIn("merge=true", out)
        self.assertIn(f"Checked {TODAY}.", self.proposal("change.patch"))

    def test_changed_rules_without_an_edit_are_reviewed_before_the_dates_are_renewed(self):
        self.commit(self.project, {"CONTRIBUTING.md": f"Be kind.\n{RULE}\n"}, days_ago(1))
        self.page(days_ago(30))
        nothing = answer(changes=[], elsewhere=[])
        for finding, merge in ((NOTE, "merge=true"), (BLOCKING, "merge=false")):
            with self.subTest(merge):
                shutil.rmtree(self.here / "tmp", ignore_errors=True)
                self.git(self.here, "checkout", "--quiet", PAGE)
                self.step("collect")
                self.step("update", FAKE_ANSWER=nothing)
                self.assertIn("review.json", self.step("package", fails=True))
                review = answer(findings=[finding])
                self.step("review", FAKE_ANSWER="\n".join([review, nothing, review]))
                out = self.step("package")
                self.assertIn("propose=true", out)
                self.assertIn(merge, out)

    def test_an_edit_is_proposed_with_its_rule_and_its_review(self):
        self.commit(self.project, {"CONTRIBUTING.md": f"Be kind.\n{RULE}\n"}, days_ago(1))
        self.page(days_ago(5))
        self.assertIn("changed=true", self.step("collect"))
        change = {**SIGN_OFF, "what": "Thanks @someone, see https://github.com/acme/demo/pull/7 and #7."}
        update = answer(changes=[change], elsewhere=[])
        self.step("update", FAKE_EDIT=f"echo 'Sign off.' >> {PAGE}", FAKE_ANSWER=update)
        self.step("review", FAKE_ANSWER=answer(findings=[NOTE]))
        out = self.step("package")
        self.assertIn("propose=true", out)
        self.assertIn("merge=true", out)
        self.assertIn("+Sign off.", self.proposal("change.patch"))
        self.assertIn(f"Checked {TODAY}", self.proposal("change.patch"))
        body = self.proposal("body.md")
        self.assertIn(f"CONTRIBUTING.md): `{RULE}`\n", body)
        self.assertIn("It would merge this.\n\n- **demo.md**: Could be shorter.", body)
        self.assertIn("no person reads it first", body)
        for link in ("@someone", "https://github.com/acme/demo/pull", "#7"):
            self.assertNotIn(link, body)

    def test_an_edit_that_still_has_a_blocking_finding_after_one_fix_waits(self):
        self.edit(SIGN_OFF)
        review, fix = answer(findings=[BLOCKING]), answer(changes=[SIGN_OFF], elsewhere=[])
        self.step("review", FAKE_ANSWER="\n".join([review, fix, review]))
        self.assertEqual((self.root / "calls").read_text(), "\n" * 3)
        self.assert_waits("The last review has a blocking finding.")
        self.assertIn("Blocking: **demo.md**: Too short.", self.proposal("body.md"))

    def test_a_quote_that_is_not_in_its_rule_file_waits(self):
        for quote in ("Nobody wrote this.", "", "Read this."):  # The last one is in AGENTS.md.
            with self.subTest(quote):
                self.edit(SIGN_OFF, {**SIGN_OFF, "quote": quote})
                self.step("review", FAKE_ANSWER=answer(findings=[]))
                self.assert_waits("A quoted rule was not found in the file that the agent names for it.")
                self.assertIn(f"`{quote}` **(These words are not in the file.)**", self.proposal("body.md"))

    def test_a_rule_that_the_project_removed_can_be_quoted(self):
        self.edit({**SIGN_OFF, "quote": "Say hello."})
        self.step("review", FAKE_ANSWER=answer(findings=[]))
        self.assertIn("merge=true", self.step("package"))
        self.assertIn("`Say hello.` (The project removed these words.)", self.proposal("body.md"))

    def test_a_rule_that_is_not_from_a_changed_file_of_the_pages_own_project_waits(self):
        other = PAGE.replace("demo", "other")
        for wrong in ({"path": "src.py"}, {"repo": "acme/other"}, {"page": other}):
            with self.subTest(wrong):
                self.edit(SIGN_OFF, {**SIGN_OFF, **wrong}, also=other)
                self.step("review", FAKE_ANSWER=answer(findings=[]))
                self.assert_waits("A quoted rule was not found in the file that the agent names for it.")
                self.assertIn("names no changed rule file of the page's project", self.proposal("body.md"))

    def test_an_edited_page_without_a_reason_waits(self):
        self.edit()
        self.step("review", FAKE_ANSWER=answer(findings=[]))
        self.assert_waits("A page changed, and the agent gave no reason for it.")

    def test_what_the_agent_may_not_edit_waits(self):
        self.edit(SIGN_OFF, elsewhere=[{"what": "A default is wrong.", "quote": RULE, **WHERE}])
        self.step("review", FAKE_ANSWER=answer(findings=[]))
        self.assert_waits("The agent found something wrong that it may not edit.")
        self.assertIn("A default is wrong.", self.proposal("body.md"))

    def test_a_change_of_our_defaults_waits(self):
        self.edit(SIGN_OFF)
        page = self.here / PAGE
        page.write_text(page.read_text().replace("Checked", "\n## Our defaults\n\nOurs.\n\n## CI\n\nChecked"))
        self.git(self.here, "commit", "--quiet", "-am", "x")
        for old, waits in (("Ours.", True), ("## CI\n", False)):
            with self.subTest(old):
                shutil.rmtree(self.here / "tmp/refresh-pages/proposal", ignore_errors=True)
                self.git(self.here, "checkout", "--quiet", PAGE)
                page.write_text(page.read_text().replace(old, f"{old} New."))
                self.step("review", FAKE_ANSWER=answer(findings=[]))
                if waits:
                    self.assert_waits('The edit changes "Our defaults", which only a person may change.')
                else:
                    self.assertIn("merge=true", self.step("package"))

    def test_a_fix_is_reviewed_again_and_merges(self):
        self.edit(SIGN_OFF)
        other = {**SIGN_OFF, "what": "Agents read this first.", "path": "AGENTS.md", "quote": "Read this."}
        # Each agent must find what it works on: the fix the first review, and the second review only the fixed edit.
        look = f"""case $call in
            2) grep -q 'Too short' tmp/refresh-pages/review.json && echo 'With -s.' >> {PAGE}; echo "$*" > "$0.prompt";;
            3) ls tmp/refresh-pages > "$0.files"; cp tmp/refresh-pages/page.diff "$0.diff";;
        esac"""
        answers = [answer(findings=[BLOCKING]), answer(changes=[SIGN_OFF, other], elsewhere=[]), answer(findings=[])]
        self.step("review", FAKE_EDIT=look, FAKE_ANSWER="\n".join(answers))
        self.assertIn("Now fix your edit", (self.root / "claude.prompt").read_text())
        self.assertIn(f"--allowedTools Edit(/{PAGE}) --", (self.root / "claude.prompt").read_text())
        self.assertNotIn("review.json", (self.root / "claude.files").read_text())
        self.assertIn("+Sign off.\n+With -s.", (self.root / "claude.diff").read_text())
        self.assertIn("merge=true", self.step("package"))
        for text in ("Commits now need a sign-off.", "Agents read this first.", "It would merge this.", "Too short."):
            self.assertIn(text, self.proposal("body.md"))

    def test_an_edit_that_the_fix_took_back_is_reviewed_too(self):
        for finding, result in ((NOTE, "propose=false"), (BLOCKING, "propose=true")):
            with self.subTest(result):
                self.edit()
                take_back = f"[ $call != 2 ] || git checkout --quiet {PAGE}"
                answers = [answer(findings=[BLOCKING]), answer(changes=[], elsewhere=[]), answer(findings=[finding])]
                self.step("review", FAKE_EDIT=take_back, FAKE_ANSWER="\n".join(answers))
                out = self.step("package")
                self.assertIn(result, out)
                self.assertIn("merge=false", out)

    def test_an_edit_without_a_readable_review_stops_the_run(self):
        fix = answer(changes=[SIGN_OFF], elsewhere=[])
        for answers in ("", "not JSON", "\n".join([answer(findings=[BLOCKING]), fix, "not JSON"])):
            with self.subTest(answers):
                self.edit(SIGN_OFF)
                self.step("review", fails=True, FAKE_ANSWER=answers)
                self.assertIn("review.json", self.step("package", fails=True))
                self.assertFalse((self.here / "tmp/refresh-pages/proposal").exists())

    def test_changed_rules_without_an_agents_answer_stop_the_run(self):
        self.commit(self.project, {"CONTRIBUTING.md": f"{RULE}\n"}, days_ago(1))
        self.page(days_ago(30))
        self.assertIn("changed=true", self.step("collect"))
        self.assertIn("update.json", self.step("package", fails=True))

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
