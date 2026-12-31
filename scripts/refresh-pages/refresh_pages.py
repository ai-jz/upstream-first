#!/usr/bin/env python3
"""Keep the project pages true to the contribution rules of the projects they describe.

    refresh_pages.py collect   find what each project changed in its rules since its page was last checked
    refresh_pages.py update    let an agent edit the pages from that
    refresh_pages.py review    let a second agent, which did not write the edit, review it
    refresh_pages.py package   check the edit, set the dates, and write the patch and the pull request's text

Run them from the repository root, in this order. They work in tmp/refresh-pages/, which git ignores.
`.github/workflows/refresh-pages.yml` runs them and opens the pull request. A page takes part when it says
"Checked YYYY-MM-DD"; that date is the only state from one run to the next.
"""

import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

# Before you change these, read "Refreshing the project pages" in CLAUDE.md.
MODEL, EFFORT = "claude-opus-5-6", "xhigh"

HERE = Path(__file__).resolve().parent
WORK = Path("tmp/refresh-pages")
PAGES = Path("plugins/upstream-first/skills/contribute-upstream/references")
CHECKED = re.compile(r"\bChecked (\d{4}-\d\d-\d\d)\b")
# A link to a project's repository, or to a file in it; not one to an issue or a pull request.
LINK = re.compile(r"https://github\.com/([\w-]+/[\w.-]*\w)(?:/(?:blob|tree)/main/([^)#\s]+)|(?=\)))")
# Where projects keep the rules for contributors and their agents. The Markdown files that a page links count too.
RULES = re.compile(
    r"(?!readme|changelog)[^/]+\.mdx?"  # CONTRIBUTING.md, AGENTS.md, REVIEW.md and others at the top
    r"|\.github/(PULL_REQUEST_TEMPLATE/)?[^/]+\.md"
    r"|(.*/)?[^/]*contribut[^/]*(/.*)?\.mdx?"
    r"|(\.(agents|claude)/)?skills/([^/]+-)?pr(-[^/]+)?/SKILL\.md",
    re.IGNORECASE,
)
# With nothing to change, a pull request sets only the dates when one is this old, so that readers can trust them.
STALE = datetime.timedelta(days=28)


def record(**fields):
    return {"type": "object", "additionalProperties": False, "required": list(fields), "properties": fields}


TEXT = {"type": "string"}
SOURCE = {"repo": TEXT, "path": TEXT, "quote": TEXT}
SCHEMAS = {
    "update": record(
        changes={"type": "array", "items": record(page=TEXT, what=TEXT, **SOURCE)},
        elsewhere={"type": "array", "items": record(what=TEXT, **SOURCE)},
    ),
    "review": record(
        findings={"type": "array", "items": record(page=TEXT, blocking={"type": "boolean"}, finding=TEXT)},
    ),
}


def git(*args, cwd="."):
    done = subprocess.run(["git", *args], cwd=cwd, check=True, stdout=subprocess.PIPE, text=True, errors="replace")
    return done.stdout


def output(name, value):
    """Tell the workflow's next steps, and the log."""
    line = f"{name}={'true' if value else 'false'}"
    print(line)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as file:
            print(line, file=file)


def load(name):
    return json.loads((WORK / name).read_text())


def save(name, value):
    (WORK / name).write_text(json.dumps(value, indent=1) + "\n")


def dated_pages():
    """The pages that take part, with their dates."""
    dates = {str(page): CHECKED.search(page.read_text()) for page in sorted(PAGES.glob("*.md"))}
    return {page: date[1] for page, date in dates.items() if date}


def collect():
    WORK.mkdir(parents=True)
    today = datetime.datetime.now(datetime.timezone.utc).date()
    pages, projects = dated_pages(), []
    for page, checked in pages.items():
        linked = {}
        for repo, path in LINK.findall(Path(page).read_text()):
            linked.setdefault(repo, set()).update([path] if path else [])
        projects += [compare(page, checked, repo, paths) for repo, paths in linked.items()]
    stale = any(today - datetime.date.fromisoformat(checked) >= STALE for checked in pages.values())
    save("batch.json", {"today": str(today), "stale": stale, "projects": projects})
    for project in projects:
        print(f"{project['repo']}: {', '.join(project['changed'] + project['missing']) or 'no rule changed'}")
    output("changed", any(project["changed"] or project["missing"] for project in projects))


def compare(page, checked, repo, linked):
    """List the rule files that changed since the start of that day, and save their text and the diff."""
    name = f"{Path(page).stem}-{repo.replace('/', '-')}"
    clone, files, diff = WORK / f"{name}.git", WORK / name, WORK / f"{name}.diff"
    # Only the commits; git fetches the few folders and files it needs.
    git("clone", "--quiet", "--bare", "--filter=tree:0", "--single-branch", f"https://github.com/{repo}", str(clone))
    head = git("rev-parse", "HEAD", cwd=clone).strip()
    # Only the main line: an older commit of a branch that was merged later already has the change.
    base = git("rev-list", "-1", "--first-parent", f"--before={checked}T00:00:00Z", head, cwd=clone).strip()
    present = git("ls-tree", "-r", "-t", "--name-only", head, cwd=clone).splitlines()
    changed = git("diff", "--name-only", "--no-renames", base, head, cwd=clone).splitlines()
    changed = [path for path in changed if RULES.fullmatch(path) or path in linked and path.endswith((".md", ".mdx"))]
    missing = sorted(path for path in linked if path.rstrip("/") not in present)
    if changed:
        diff.write_text(git("diff", "--no-renames", base, head, "--", *changed, cwd=clone))
        for path in changed:
            if path in present:
                # .txt, so that Claude Code reads another project's AGENTS.md or skill as text, not as instructions.
                file = files / f"{path}.txt"
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(git("show", f"{head}:{path}", cwd=clone))
    return {
        "page": page, "checked": checked, "repo": repo, "base": base, "head": head, "changed": changed,
        "missing": missing, "diff": str(diff) if changed else None, "files": str(files) if changed else None,
    }


def run_agent(role, *flags):
    command = ["claude", "-p", "--restricted", "--strict-mcp-config", "--no-session-persistence"]
    command += ["--permission-mode", "dontAsk", "--model", MODEL, "--effort", EFFORT, *flags]
    command += ["--output-format", "json", "--json-schema", json.dumps(SCHEMAS[role])]
    done = subprocess.run([*command, (HERE / f"{role}.md").read_text()], stdout=subprocess.PIPE, text=True)
    result = json.loads(done.stdout)
    if done.returncode or result.get("is_error") or "structured_output" not in result:
        sys.exit(f"The {role} agent did not finish ({result.get('subtype')}): {str(result.get('result'))[:500]}")
    save(f"{role}.json", result["structured_output"])
    print(json.dumps(result["structured_output"], indent=1))


def edited():
    """The pages that differ from the commit. Anything else that differs is an error."""
    allowed = {f" M {page}" for page in dated_pages()}
    status = git("status", "--porcelain", "--untracked-files=all").splitlines()
    if not set(status) <= allowed:
        sys.exit(f"Only the project pages may change, but git status shows: {sorted(set(status) - allowed)}")
    return {line[3:] for line in status}


def update():
    edits = [f"Edit(/{page})" for page in dated_pages()]
    run_agent("update", "--tools", "Read,Glob,Grep,Edit", "--allowedTools", *edits, "--max-budget-usd", "10")


def review():
    if edited():
        (WORK / "page.diff").write_text(git("diff"))
        run_agent("review", "--tools", "Read,Glob,Grep", "--max-budget-usd", "5")


def package():
    batch, pages = load("batch.json"), edited()
    found = load("update.json") if (WORK / "update.json").exists() else {"changes": [], "elsewhere": []}
    unedited = {Path(item["page"]).name for item in found["changes"]} - {Path(page).name for page in pages}
    if unedited:
        sys.exit(f"The agent reports a change to a page that it did not edit: {sorted(unedited)}")
    propose = bool(pages or found["elsewhere"] or batch["stale"])
    if propose:
        for page in map(Path, dated_pages()):
            page.write_text(CHECKED.sub(f"Checked {batch['today']}", page.read_text(), count=1))
        names = ", ".join(sorted(Path(page).stem for page in pages))
        proposal = {
            "change.patch": git("diff"),
            "title.txt": f"docs: follow the current rules ({names})\n" if pages else "docs: set the checked dates\n",
            "body.md": "\n".join(body(batch, pages, found)) + "\n",
        }
        token = os.environ.get("CLAUDE_CODE_OAUTH_TOKEN")
        if token and any(token in text for text in proposal.values()):
            sys.exit("The proposal contains the Claude token, so nothing is published.")
        (WORK / "proposal").mkdir()
        for name, text in proposal.items():
            (WORK / "proposal" / name).write_text(text)
    output("propose", propose)


def body(batch, pages, found):
    """The lines of the pull request's description."""
    projects = batch["projects"]
    yield "This run looked for changes in each project's own rules since the date on its page."
    if pages:
        yield "\n## What changes\n"
        for item in found["changes"]:
            yield f"- **{plain(Path(item['page']).name)}**: {plain(item['what'])} {source(item, projects)}"
        for page in sorted(pages - {item["page"] for item in found["changes"]}):
            yield f"- **{Path(page).name}** changed, but the agent gave no reason. Read its diff closely."
        review = load("review.json")
        yield "\n## Review\n\nA second agent, which did not write the change, compared it with the rules."
        blocked = any(item["blocking"] for item in review["findings"])
        yield "**It would not merge this as it is.**\n" if blocked else "It would merge this.\n"
        for item in review["findings"]:
            blocking = "Blocking: " if item["blocking"] else ""
            yield f"- {blocking}**{plain(Path(item['page']).name)}**: {plain(item['finding'])}"
    else:
        yield "No page needs an edit, so this sets only the dates."
    if found["elsewhere"]:
        yield "\n## For a person to decide\n\nThe agent may not edit these, and after a merge no run reports them again:\n"
        for item in found["elsewhere"]:
            yield f"- {plain(item['what'])} {source(item, projects)}"
    yield "\n## Compared\n\n| Project | Since | Rule files that changed |\n| --- | --- | --- |"
    for item in projects:
        url = f"https://github.com/{item['repo']}/compare/{item['base'][:12]}...{item['head'][:12]}"
        files = [f"`{path}`" for path in item["changed"]] + [f"`{path}` is gone" for path in item["missing"]]
        yield f"| [{item['repo']}]({url}) | {item['checked']} | {', '.join(files) or 'none'} |"
    yield "\nRead the diff, then mark this ready and merge it. If you close it, the next run starts from the old dates."


def plain(text):
    """An agent's words, changed so that they notify nobody and link to no other project's issue or pull request."""
    text = re.sub(r"https?://", "", " ".join(text.split())).replace("<", "&lt;")
    return re.sub(r"@(?=\w)|#(?=\d)", lambda sign: sign[0] + "\u200b", text)


def source(item, projects):
    """The rule that a change rests on: a link, and the quoted words after a check that the rule file has them."""
    same_repo = [project for project in projects if project["repo"] == item["repo"]]
    if any(item["path"] in project["missing"] for project in same_repo):
        return f"`{item['path']}` is gone from {item['repo']}."
    named = [project for project in same_repo if item["path"] in project["changed"]]
    if not named:
        return "**(No changed rule file was named for this.)**"
    project = named[0]
    file = Path(project["files"]) / f"{item['path']}.txt"
    text = Path(project["diff"]).read_text() + (file.read_text() if file.exists() else "")
    note = "" if squeeze(item["quote"]) in squeeze(text) else " **(These words are not in the file.)**"
    link = f"https://github.com/{item['repo']}/blob/{project['head']}/{item['path']}"
    quote = " ".join(item["quote"].split()).replace("`", "'")
    return f"[{item['path']}]({link}): `{quote}`{note}"


def squeeze(text):
    """Without line breaks and a diff's signs, so that a quote is found wherever its lines were wrapped."""
    return re.sub(r"[\s+-]+", " ", text).strip()


if __name__ == "__main__":
    steps = {"collect": collect, "update": update, "review": review, "package": package}
    if len(sys.argv) != 2 or sys.argv[1] not in steps:
        sys.exit(__doc__)
    steps[sys.argv[1]]()
