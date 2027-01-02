#!/usr/bin/env python3
"""Keep the project pages true to the contribution rules of the projects they describe.

    refresh_pages.py collect   find what each project changed in its rules since its page was last checked
    refresh_pages.py update    let an agent edit the pages from that
    refresh_pages.py review    let a second agent, which did not write the edit, review it, with at most one fix
    refresh_pages.py package   check the edit, decide whether it merges without a person, set the dates, and write the
                               patch and the pull request's text

Run them from the repository root, in this order. They work in tmp/refresh-pages/, which git ignores.
`.github/workflows/refresh-pages.yml` runs them, opens the pull request, and merges it if `package` says so. A page
takes part when it says "Checked YYYY-MM-DD"; that date is the only state from one run to the next.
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
        findings={"type": "array", "items": record(page=TEXT, finding=TEXT, blocking={"type": "boolean"})},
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
    output("changed", compared({"projects": projects}))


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


def run_agent(role, prompt, *flags):
    command = ["claude", "-p", "--restricted", "--strict-mcp-config", "--no-session-persistence"]
    command += ["--permission-mode", "dontAsk", "--model", MODEL, "--effort", EFFORT, *flags]
    command += ["--output-format", "json", "--json-schema", json.dumps(SCHEMAS[role])]
    done = subprocess.run([*command, prompt], stdout=subprocess.PIPE, text=True)
    result = json.loads(done.stdout)
    if done.returncode or result.get("is_error") or "structured_output" not in result:
        sys.exit(f"The {role} agent did not finish ({result.get('subtype')}): {str(result.get('result'))[:500]}")
    save(f"{role}.json", result["structured_output"])
    print(json.dumps(result["structured_output"], indent=1))


def edited():
    """The names of the pages that differ from the commit. Anything else that differs is an error."""
    allowed = {f" M {page}" for page in dated_pages()}
    status = git("status", "--porcelain", "--untracked-files=all").splitlines()
    if not set(status) <= allowed:
        sys.exit(f"Only the project pages may change, but git status shows: {sorted(set(status) - allowed)}")
    return {Path(line).name for line in status}


def update(fix=""):
    edits = [f"Edit(/{page})" for page in dated_pages()]
    prompt = (HERE / "update.md").read_text() + fix
    run_agent("update", prompt, "--tools", "Read,Glob,Grep,Edit", "--allowedTools", *edits, "--max-budget-usd", "10")


def review():
    """Review the edit. If that blocks it, let the first agent fix it once, and review the result.

    New dates hide the changes from the next run, so "nothing to edit" has a review too before the dates are renewed.
    """
    batch = load("batch.json")
    if edited() or batch["stale"] and compared(batch):
        review_edit()
        if blocks(load("review.json")):
            save("first.json", load("review.json"))
            update("\n" + (HERE / "fix.md").read_text())
            review_edit()


def review_edit():
    (WORK / "review.json").unlink(missing_ok=True)  # An earlier review is about an earlier edit.
    (WORK / "page.diff").write_text(git("diff"))
    run_agent("review", (HERE / "review.md").read_text(), "--tools", "Read,Glob,Grep", "--max-budget-usd", "5")


def compared(batch):
    """Whether the first agent had something to compare."""
    return any(project["changed"] or project["missing"] for project in batch["projects"])


def blocks(review):
    return any(item["blocking"] for item in review["findings"])


def package():
    batch, pages = load("batch.json"), edited()
    # What the agent returned. If it had something to compare and its file is missing, the run stops here.
    found = load("update.json") if compared(batch) else {"changes": [], "elsewhere": []}
    first = load("first.json") if (WORK / "first.json").exists() else None
    unedited = page_names(found) - pages
    if unedited:
        sys.exit(f"The agent reports a change to a page that it did not edit: {sorted(unedited)}")
    # These have a review, also an edit that the fix took back. A missing file stops the run too.
    review = load("review.json") if pages or first or batch["stale"] and compared(batch) else None
    waits = list(reasons_to_wait(batch["projects"], pages, found, review))
    propose = bool(pages or waits or batch["stale"])
    if propose:
        for page in map(Path, dated_pages()):
            page.write_text(CHECKED.sub(f"Checked {batch['today']}", page.read_text(), count=1))
        names = ", ".join(sorted(Path(page).stem for page in pages))
        proposal = {
            "change.patch": git("diff"),
            "title.txt": f"docs: follow the current rules ({names})\n" if pages else "docs: set the checked dates\n",
            "body.md": "\n".join(body(batch, pages, found, first, review, waits)) + "\n",
        }
        token = os.environ.get("CLAUDE_CODE_OAUTH_TOKEN")
        if token and any(token in text for text in proposal.values()):
            sys.exit("The proposal contains the Claude token, so nothing is published.")
        (WORK / "proposal").mkdir()
        for name, text in proposal.items():
            (WORK / "proposal" / name).write_text(text)
    output("propose", propose)
    output("merge", propose and not waits)


def page_names(found):
    return {Path(item["page"]).name for item in found["changes"]}


def reasons_to_wait(projects, pages, found, review):
    """Why a person must decide, in plain words. Without a reason, the workflow merges the pull request."""
    if review and blocks(review):
        yield "The last review has a blocking finding."
    if not all(source(item, projects)[1] for item in found["changes"]):
        yield "A quoted rule was not found in the file that the agent names for it."
    if pages - page_names(found):
        yield "A page changed, and the agent gave no reason for it."
    if any(defaults((PAGES / page).read_text()) != defaults(git("show", f"HEAD:{PAGES / page}")) for page in pages):
        yield 'The edit changes "Our defaults", which only a person may change.'
    if found["elsewhere"]:
        yield "The agent found something wrong that it may not edit."


def defaults(text):
    return re.findall(r"^## Our defaults$.*?(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)


def body(batch, pages, found, first, review, waits):
    """The lines of the pull request's description."""
    projects = batch["projects"]
    yield "This run looked for changes in each project's own rules since the date on its page."
    if waits:
        yield "\n## Why this waits for a person\n"
        yield from (f"- {reason}" for reason in waits)
    if pages:
        yield "\n## What changes\n"
        for item in found["changes"]:
            yield f"- **{plain(Path(item['page']).name)}**: {plain(item['what'])} {source(item, projects)[0]}"
        for page in sorted(pages - page_names(found)):
            yield f"- **{page}** changed, but the agent gave no reason. Read its diff closely."
    else:
        yield "\nNo page needs an edit, so this sets only the dates."
    if first:
        yield "\n## First review\n\nIt blocked the edit, and the first agent then had one chance to fix it:\n"
        yield from findings(first)
    if review:
        yield "\n## Review\n\nA second agent, which did not write the change, compared it with the rules."
        yield "**It would not merge this as it is.**\n" if blocks(review) else "It would merge this.\n"
        yield from findings(review)
    if found["elsewhere"]:
        yield "\n## For a person to decide\n\nThe agent may not edit these, and after a merge no run reports them again:\n"
        for item in found["elsewhere"]:
            yield f"- {plain(item['what'])} {source(item, projects)[0]}"
    yield "\n## Compared\n\n| Project | Since | Rule files that changed |\n| --- | --- | --- |"
    for item in projects:
        url = f"https://github.com/{item['repo']}/compare/{item['base'][:12]}...{item['head'][:12]}"
        files = [f"`{path}`" for path in item["changed"]] + [f"`{path}` is gone" for path in item["missing"]]
        yield f"| [{item['repo']}]({url}) | {item['checked']} | {', '.join(files) or 'none'} |"
    if waits:
        yield "\nRead the diff, then mark this ready and merge it."
        yield "If you close it, the next run starts from the old dates."
    else:
        yield "\nThe run merges this by itself, and no person reads it first. If a change is wrong, correct the page."
        yield "A revert also brings back the old date, and the next run then compares the same changes again."
        yield "If this is still open, GitHub refused the merge, and the run's log says why."


def findings(review):
    for item in review["findings"]:
        blocking = "Blocking: " if item["blocking"] else ""
        yield f"- {blocking}**{plain(Path(item['page']).name)}**: {plain(item['finding'])}"


def plain(text):
    """An agent's words, changed so that they notify nobody and link to no other project's issue or pull request."""
    text = re.sub(r"https?://", "", " ".join(text.split())).replace("<", "&lt;")
    return re.sub(r"@(?=\w)|#(?=\d)", lambda sign: sign[0] + "\u200b", text)


def source(item, projects):
    """The rule that a change rests on: a link with the quoted words, and whether the project has or had them there."""
    # A project's rules can change only its own page. An entry in `elsewhere` names no page.
    page = Path(item.get("page", "")).name
    own = [each for each in projects if each["repo"] == item["repo"] and page in ("", Path(each["page"]).name)]
    if any(item["path"] in project["missing"] for project in own):
        return f"`{item['path']}` is gone from {item['repo']}.", True
    named = [project for project in own if item["path"] in project["changed"]]
    if not named:
        return "**(This names no changed rule file of the page's project.)**", False
    project = named[0]
    file = Path(project["files"]) / f"{item['path']}.txt"
    diffs = re.split(r"^diff --git ", Path(project["diff"]).read_text(), flags=re.MULTILINE)
    before = "".join(diff for diff in diffs if diff.startswith(f"a/{item['path']} b/"))
    now = file.read_text() if file.exists() else ""
    words = squeeze(item["quote"])
    found = words != "" and words in squeeze(before + now)
    note = "" if words in squeeze(now) else " (The project removed these words.)"
    note = note if found else " **(These words are not in the file.)**"
    link = f"https://github.com/{item['repo']}/blob/{project['head']}/{item['path']}"
    quote = " ".join(item["quote"].split()).replace("`", "'")
    return f"[{item['path']}]({link}): `{quote}`{note}", found


def squeeze(text):
    """Without line breaks and a diff's signs, so that a quote is found wherever its lines were wrapped."""
    return re.sub(r"[\s+-]+", " ", text).strip()


if __name__ == "__main__":
    steps = {"collect": collect, "update": update, "review": review, "package": package}
    if len(sys.argv) != 2 or sys.argv[1] not in steps:
        sys.exit(__doc__)
    steps[sys.argv[1]]()
