#!/usr/bin/env python3
"""PreToolUse hook (Bash): keep an upstream pull request a draft until its homework is done.

A ready pull request asks maintainers to review it, and an agent that has just finished the code
tends to call it ready with a check still missing. For the owners and repositories in UPSTREAMS,
`gh pr create` must therefore make a draft, and `gh pr ready` is stopped until the agent writes down what
it did for each item, for the current head. The same holds for these calls through `gh api`, the only
form that works in Claude Code's cloud sessions. It is a reminder, not a security control: it reads only
`gh pr` commands and REST paths written out in Bash, not GraphQL, and lets a command through when it
cannot tell which repository it acts on.
"""

from __future__ import annotations

import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

SMG = "smg-project/smg"
UPSTREAMS = {
    "ai-dynamo",
    "ai-jz/upstream-first",
    "lmcache",
    "ome-projects",
    "ovg-project",
    "sgl-project",
    "smg-project",
    "vllm-project",
}
COMMAND = re.compile(r"(?<![\w'\"`./-])gh[ \t]+(?:pr[ \t]+(create|new|ready)|api)\b")
DRAFT = re.compile(r"--draft(?:=true)?|-[efw]*d[efw]*")
# Without a number, the path that opens a pull request; with one, the path that marks it ready.
PATH = re.compile(
    r"(?:https://api\.github\.com)?/?repos/([^/]+/[^/]+)/pulls(?:/([^/]+)/ccr/ready_for_review)?"
)
EVIDENCE = re.compile(r"\bREADY_CHECKED=(?:'[^']+'|\"[^\"]+\")")
COMMIT = re.compile(r"\b[0-9a-f]{7,40}\b")
SKILL = Path(__file__).resolve().parents[1] / "skills/contribute-upstream/SKILL.md"
CHECKLIST = re.compile(r"^Mark it ready .+\n\n((?:\d\. .+\n)+)", re.MULTILINE)


def words_of(text: str) -> list[str]:
    """The words of the shell command that `text` starts with."""
    text = re.sub(r"\$\([^)\n]*\)", "$x", text)  # Its closing bracket would end the command.
    lexer = shlex.shlex(text, posix=True, punctuation_chars=";&|)\n")
    lexer.whitespace, lexer.whitespace_split, lexer.commenters = " \t", True, ""
    words: list[str] = []
    try:
        for word in lexer:
            if word and word[0] in ";&|)\n":
                break
            words.append(word)
    except ValueError:  # An unclosed quote: keep what came before it.
        pass
    return words


def target(before: str, words: list[str], ready: bool) -> tuple[str | None, str | None]:
    """The repository the command names, if any, and the pull request `ready` acts on, if named."""
    repo, selector, rest = None, None, iter(words)
    for word in rest:
        if word in ("-R", "--repo"):
            repo = next(rest, None)
        elif given := re.match(r"(?:--repo=|-R=?)(.+)", word):
            repo = given[1]
        elif ready and not word.startswith("-"):
            selector = selector or word
    if url := re.match(r"https://github\.com/([^/]+/[^/]+)/pull/(\d+)", selector or ""):
        return url[1], url[2]
    if not repo and (given := re.search(r"\bGH_REPO=[\"']?([^\s\"']+)", before)):
        repo = given[1]
    return repo and re.sub(r"^(?:https://)?github\.com/", "", repo), selector


def api_call(words: list[str]) -> tuple[str | None, str | None, bool] | None:
    """What a `gh api` command that opens a pull request or marks one ready acts on, and if it is a draft."""
    path = next(filter(None, map(PATH.fullmatch, words)), None)
    options = "\n".join(word.replace("\n", " ") for word in words)
    method = re.search(r"^(?:-X|--method)[\n=]?(\w+)$", options, re.MULTILINE)
    fields = re.search(r"^(?:-[fF]|--(?:raw-)?field|--input)", options, re.MULTILINE)
    # With fields and no method, gh sends a POST.
    if not path or not (method[1].upper() == "POST" if method else fields):
        return None
    # With --input, gh puts the fields in the address, where `draft` does nothing.
    draft = re.search(r"^(?:-F|--field)[\n=]?draft=true$", options, re.MULTILINE)
    draft = bool(draft) and not re.search(r"^--input\b", options, re.MULTILINE)
    return None if "{" in path[1] else path[1], path[2], draft


def folder_of(event: dict, before: str) -> Path:
    """The folder the command runs in, after any `cd` in front of it."""
    folder = Path(event.get("cwd") or ".")
    moved = re.findall(r"(?:^|[;&|(\n])[ \t]*cd[ \t]+([^\s;&|]+)", before)
    return folder / Path(moved[-1].strip("'\"")).expanduser() if moved else folder


def gh(words: list[str], folder: Path) -> str:
    """What this gh command prints, or nothing when it fails."""
    try:
        out = subprocess.run(
            ["gh", *words], cwd=folder, capture_output=True, text=True, timeout=12, check=True
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return out.stdout.strip()


def known(repo: str) -> bool:
    return not UPSTREAMS.isdisjoint((repo.lower(), repo.lower().split("/")[0]))


def upstream(named: str | None, folder: Path, action: str | None) -> str | None:
    """The upstream repository that this `gh pr` action, or `gh api` when it is None, acts on, or None."""
    if named:
        return named if known(named) else None
    if not action:  # Let `gh api` fill in the path itself, since `gh pr` may choose another remote.
        repos = gh(["api", "repos/{owner}/{repo}", "--jq", ".full_name"], folder)
    else:
        query = ".nameWithOwner"
        if action != "ready":  # From a clone of a fork it may go to the parent, so check that one too.
            query += ', (.parent | if . then .owner.login + "/" + .name else empty end)'
        repos = gh(["repo", "view", "--json", "nameWithOwner,parent", "--jq", query], folder)
    return next(filter(known, repos.splitlines()), None)


def head_and_body(repo: str, number: str | None, folder: Path) -> tuple[str, str]:
    """The pull request's head commit and description, both empty when GitHub does not show them."""
    if number and number.isdigit():  # REST, because cloud sessions refuse `gh pr view`.
        out = gh(["api", f"repos/{repo}/pulls/{number}", "--jq", ".head.sha, .body"], folder)
    else:
        # Without a number, gh finds the branch's own pull request, and refuses a repository name.
        view = [number, "-R", repo] if number else []
        out = gh(["pr", "view", *view, "--json", "headRefOid,body", "--jq", ".headRefOid, .body"], folder)
    head, _, body = out.partition("\n")
    return head, body


def stop(message: str) -> None:
    print(message, file=sys.stderr)
    sys.exit(2)  # The exit code that blocks the command.


def main() -> None:
    event = json.load(sys.stdin)
    command = ((event.get("tool_input") or {}).get("command") or "").replace("\\\n", " ")
    # Of the evidence, only the commits it names matter here; its other words could read as a command.
    command = EVIDENCE.sub(lambda given: "READY_CHECKED=" + "-".join(COMMIT.findall(given[0])), command)
    last = 0
    for found in COMMAND.finditer(command):
        before, words = command[: found.start()], words_of(command[found.end() :])
        # Evidence settles only the command it stands in front of.
        checked = re.search(r"\bREADY_CHECKED=(\S+)", command[last : found.start()])
        if {"--help", "-h", "--undo"} & set(words):
            continue
        if found[1]:
            ready, how = found[1] == "ready", "`--draft` right after `gh pr create`"
            named, number = target(before, words, ready)
            draft = any(DRAFT.fullmatch(word) for word in words)
        elif call := api_call(words):
            named, number, draft = call
            named = named or target(before, [], False)[0]
            ready, how = bool(number), "`-F draft=true` right after `gh api`, and no `--input`"
        else:
            continue
        last = found.end()
        folder = folder_of(event, before)
        repo = upstream(named, folder, found[1])
        if not repo:
            continue
        if not ready:
            if not draft:
                stop(
                    f"Stopped: open the pull request to {repo} as a draft, with {how}. "
                    "If it is for your own fork, name that in the command."
                )
            continue
        head, body = head_and_body(repo, number, folder)
        # The one item with a fixed text, so it is read here instead of taken from the evidence.
        lacking = (
            repo.lower() == SMG and head and not re.search(r"^## For maintainers\s*$", body, re.MULTILINE)
        )
        if checked and head and head[:7] in checked[1] and not lacking:
            continue
        state = f"its head on GitHub is {head[:9]}" if head else "its head could not be read from GitHub"
        if lacking:
            state += ", and its description has no `## For maintainers` section, which this skill's SMG page asks for"
        stop(
            f"Stopped before marking {repo}#{number or ' (this branch)'} ready; {state}. First make sure that all of "
            f"these hold, as {SKILL} says:\n{CHECKLIST.search(SKILL.read_text(encoding='utf-8'))[1]}"
            "Push first, in a command of its own. Then tell the person what you found, and run the "
            "command again with READY_CHECKED='<that head, then what you did and found for each item>' "
            "in front of it, written out in full, since this hook does not expand variables. "
            "An item you cannot answer keeps the pull request a draft. This gives no authority to "
            "publish that you did not already have. If this only mentions the command in some text, "
            "write that text with your file-writing tool."
        )


if __name__ == "__main__":
    main()
