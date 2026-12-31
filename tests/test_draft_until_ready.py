"""Run the hook as an agent's harness does, with a fake `gh` that answers from the environment."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / "plugins/upstream-first/hooks/draft_until_ready.py"
HEAD = "abc1234def5678900000000000000000000000aa"
FAKE_GH = """#!/bin/sh
case "$1 $2" in
  repo*|"api repos/{owner}/{repo}") printf '%s\\n' "$FAKE_REPOS" ;;
  pr*|api*) printf '%s\\n' "$FAKE_HEAD" "$FAKE_BODY" ;;
esac
"""


class DraftUntilReady(unittest.TestCase):
    def run_hook(self, command, repos="", head=HEAD, body="## For maintainers"):
        with tempfile.TemporaryDirectory() as folder:
            gh = Path(folder) / "gh"
            gh.write_text(FAKE_GH)
            gh.chmod(0o755)
            env = {**os.environ, "PATH": f"{folder}:{os.environ['PATH']}"}
            env.update(FAKE_REPOS=repos, FAKE_HEAD=head, FAKE_BODY=body)
            event = {"cwd": folder, "tool_input": {"command": command}}
            return subprocess.run(
                [sys.executable, HOOK], input=json.dumps(event), env=env, capture_output=True, text=True
            )

    def assert_stopped(self, command, **given):
        out = self.run_hook(command, **given)
        self.assertEqual(out.returncode, 2, out.stderr)
        return out.stderr

    def assert_allowed(self, command, **given):
        out = self.run_hook(command, **given)
        self.assertEqual((out.returncode, out.stderr), (0, ""))

    def test_new_pull_request_must_be_a_draft(self):
        self.assert_stopped("gh pr create -R vllm-project/vllm --title x")
        self.assert_allowed("gh pr create -R vllm-project/vllm --draft --title x")

    def test_forms_of_the_same_command(self):
        for draft in ("-d", "-fd", "--draft=true"):
            self.assert_allowed(f"gh pr create -R vllm-project/vllm {draft}")
        self.assert_stopped("gh pr new --repo=github.com/vllm-project/vllm --title x")
        self.assert_stopped("gh pr ready https://github.com/vllm-project/vllm/pull/5")
        self.assert_stopped("gh pr ready my-branch -R vllm-project/vllm")

    def test_text_that_names_an_upstream_is_not_the_target(self):
        body = "https://github.com/vllm-project/vllm/pull/5 -R vllm-project/vllm"
        self.assert_allowed(f"gh pr create -R someone/project --title x --body '{body}'")

    def test_clone_of_a_fork_counts_as_its_parent(self):
        self.assert_stopped("gh pr create --title x", repos="someone/vllm\nvllm-project/vllm")
        self.assert_allowed("gh pr create -R someone/vllm --title x")

    def test_other_repositories_are_left_alone(self):
        self.assert_allowed("gh pr create --title x", repos="someone/project")
        self.assert_allowed("gh pr ready 5 -R someone/project")

    def test_one_repository_of_an_owner(self):
        self.assert_stopped("gh pr create -R ai-jz/upstream-first --title x")
        self.assert_allowed("gh pr create -R ai-jz/another --title x")

    def test_ready_needs_evidence_for_the_current_head(self):
        told = self.assert_stopped("gh pr ready 5 -R smg-project/smg")
        self.assertIn(HEAD[:9], told)
        self.assertIn("\n6. ", told)  # The whole list from SKILL.md.
        self.assert_allowed("READY_CHECKED='abc1234: 1. none 2. ran' gh pr ready 5 -R smg-project/smg")
        self.assert_stopped("READY_CHECKED='fff9999: old head' gh pr ready 5 -R smg-project/smg")
        self.assert_stopped("READY_CHECKED='abc1234: ran' gh pr ready 5 -R smg-project/smg", head="")

    def test_evidence_covers_one_command(self):
        one = "gh pr ready 5 -R smg-project/smg"
        self.assert_stopped(f"READY_CHECKED='abc1234: ran' {one} && {one}")

    def test_smg_description_needs_its_last_section(self):
        checked = "READY_CHECKED='abc1234: ran' gh pr ready 5 -R"
        self.assertIn("## For maintainers", self.assert_stopped(f"{checked} smg-project/smg", body="Fix"))
        self.assert_allowed(f"{checked} vllm-project/vllm", body="Fix")

    def test_opening_through_the_api_must_be_a_draft(self):
        call = "gh api repos/vllm-project/vllm/pulls -f title=x -f head=$(git branch --show-current) -f base=main"
        self.assertIn("-F draft=true", self.assert_stopped(call))
        self.assert_stopped(f"{call} -f body='add -F draft=true'")
        self.assert_stopped("gh api -X POST /repos/vllm-project/vllm/pulls --input pr.json -F draft=true")
        for draft in ("-F draft=true", "-Fdraft=true", "--field draft=true", "--field=draft=true"):
            self.assert_allowed(f"{call} {draft}")
        self.assert_allowed("gh api repos/someone/vllm/pulls -f title=x")

    def test_api_path_with_placeholders_means_the_clone(self):
        call = "gh api repos/{owner}/{repo}/pulls -f title=x"
        self.assert_stopped(call, repos="vllm-project/vllm")
        self.assert_allowed(call, repos="someone/project")
        self.assert_stopped(f"export GH_REPO=vllm-project/vllm; {call}", repos="someone/project")

    def test_ready_through_the_api_needs_the_same_evidence(self):
        call = "gh api -X POST repos/vllm-project/vllm/pulls/5/ccr/ready_for_review"
        self.assertIn(HEAD[:9], self.assert_stopped(call))
        self.assert_allowed(f"READY_CHECKED='abc1234: ran' {call}")
        self.assert_allowed(f"export READY_CHECKED='abc1234: ran'; gh api user; {call}")
        self.assert_stopped(call.replace("5", "$PR"))

    def test_api_reads_pass(self):
        self.assert_allowed("gh api repos/vllm-project/vllm/pulls")
        self.assert_allowed("gh api -X GET repos/vllm-project/vllm/pulls -f state=open")
        self.assert_allowed("gh api repos/vllm-project/vllm/pulls/5/comments -f body=x")

    def test_back_to_draft_and_unrelated_commands_pass(self):
        self.assert_allowed("gh pr ready 5 --undo -R smg-project/smg")
        self.assert_allowed("git status")

    def test_installed_command_blocks_nothing_when_the_script_is_gone(self):
        config = json.loads(HOOK.with_name("hooks.json").read_text(encoding="utf-8"))
        command = config["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
        event = json.dumps({"tool_input": {"command": "gh pr create -R vllm-project/vllm --title x"}})
        for root, code in ((HOOK.parents[1], 2), (HOOK.parent, 0)):
            env = {**os.environ, "CLAUDE_PLUGIN_ROOT": str(root), "PLUGIN_ROOT": "/elsewhere"}
            out = subprocess.run(["sh", "-c", command], input=event, env=env, capture_output=True, text=True)
            self.assertEqual(out.returncode, code, out.stderr)


if __name__ == "__main__":
    unittest.main()
