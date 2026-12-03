"""Publish TSH's verified workshop archive and prepared baseline. No Jira or Git access."""

import argparse
import hashlib
import json
import os
import re
import shutil
import tempfile
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

ARTIFACTS = (
    ".gates.md",
    "jira-tasks.md",
    "extracted-tasks.md",
    "cleaned-transcript.md",
    "workshop-context-summary.md",
    "intent-brief.md",
    "quality-review.md",
    ".roadmap-proposal.md",
)
DRAFT = ".task-baseline.pending.md"
KEY = r"[A-Z][A-Z0-9_]*-\d+"
# Standard Markdown destinations, including angle-bracket paths and one level of
# parentheses, plus reference definitions. Skip literal code and fenced examples.
DEST = r"<[^>\n]+>|(?:[^\s()<>\\]|\\.|\([^()\n]*\))+"
LINK = re.compile(
    r"(?P<code>(?P<ticks>`+).*?(?P=ticks))|(?P<prefix>\]\(\s*|^ {0,3}\[[^\]\n]+\]:[ \t]*)(?P<url>"
    + DEST
    + r")"
)


@contextmanager
def project_lock(project):
    # The OS releases this lock if the process dies. Keep the stable lock inode outside the worktree.
    token = hashlib.sha256(os.fsencode(project)).hexdigest()
    directory = Path(tempfile.gettempdir()) / (
        "tsh-closeout-" + str(getattr(os, "getuid", lambda: "user")())
    )
    directory.mkdir(mode=0o700, exist_ok=True)
    if directory.is_symlink() or (
        hasattr(os, "getuid") and directory.stat().st_uid != os.getuid()
    ):
        raise ValueError(f"Untrusted temporary lock directory: {directory}")
    with (directory / token).open("a+b") as lock:
        if os.name == "nt":
            import msvcrt

            if lock.tell() == 0:
                lock.write(b"0")
                lock.flush()
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def checked(root, path):
    if not path.is_relative_to(root) or path.resolve() != path:
        raise ValueError(f"Unexpected path or symlink: {path}")
    return path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def relocated_links(content, old, new, moved, *, task_blocks=True):
    if old.name == "jira-tasks.md" and task_blocks:
        blocks = re.split(r"(?m)(?=^###\s)", content)
        for i, block in enumerate(blocks):
            heading = block.partition("\n")[0]
            locked = "🔒" in heading or re.search(
                r"\bPROTECTED\b", heading, re.IGNORECASE
            )
            status = re.search(
                r"(?im)^\s*[*]{0,2}status[*]{0,2}\s*:[ \t*]*(?:done|cancelled|PO APPROVE)\b",
                block,
            )
            if not locked and not status:
                blocks[i] = relocated_links(block, old, new, moved, task_blocks=False)
        return "".join(blocks)

    def rewrite(match):
        if match["code"]:
            return match[0]
        dest = match["url"]
        enclosed = dest.startswith("<")
        url = urlsplit(dest[1:-1] if enclosed else dest)
        if url.scheme or url.netloc or not url.path or url.path.startswith("/"):
            return match[0]
        before = Path(os.path.normpath(old.parent / unquote(url.path)))
        after = moved.get(before, before)
        if Path(os.path.normpath(new.parent / unquote(url.path))) == after:
            return match[0]
        rel = Path(os.path.relpath(after, new.parent)).as_posix()
        path = quote(rel, safe="/-._~()") + ("/" if url.path.endswith("/") else "")
        result = url._replace(path=path).geturl()
        return match["prefix"] + ("<" + result + ">" if enclosed else result)

    lines = []
    fence = None
    for line in content.splitlines(keepends=True):
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line.rstrip("\r\n"))
        if marker and fence is None:
            fence = marker[1]
        elif fence:
            if (
                marker
                and marker[1][0] == fence[0]
                and len(marker[1]) >= len(fence)
                and not marker[2].strip()
            ):
                fence = None
        elif not line.startswith(("    ", "\t")):
            line = LINK.sub(rewrite, line)
        lines.append(line)
    return "".join(lines)


def prepare(root, live, project, dest, state):
    baseline, draft = project / "task-baseline.md", live / DRAFT
    for p in (
        dest,
        draft,
        baseline,
        project / "roadmap.md",
        *(live / f for f in ARTIFACTS),
    ):
        checked(root, p)
    if dest.exists():
        raise ValueError(f"Archive already exists: {dest}")
    if not draft.is_file():
        raise ValueError(
            f"Prepare the complete verified baseline at {draft} before archiving."
        )
    ledger = (live / ".gates.md").read_text()
    # Match the Gate 2 row syntax accepted by TSH's approvedGate2Rows. This
    # local check only closes the ledger; the upstream guard owns Jira authorization.
    gate_rows = [
        line
        for line in ledger.splitlines()
        if re.match(r"^\s*\|\s*2(?:\.0)?\s*\|", line)
    ]
    if not any(
        re.search(r"\bapproved\b", row, re.IGNORECASE)
        and not re.search(r"\bnot\s+approved\b", row, re.IGNORECASE)
        for row in gate_rows
    ):
        raise ValueError("The live ledger has no approved Gate 2.")
    tasks = (live / "jira-tasks.md").read_text()
    draft_text = draft.read_text()
    # Read explicit Jira Key fields only. Other issue keys in prose can refer to dependencies.
    synced = set(
        re.findall(r"(?im)\bJira Key\b[^\nA-Za-z0-9]{1,14}(" + KEY + r")\b", tasks)
    )
    existing = baseline.read_text() if baseline.exists() else ""
    rows = r"(?m)^\s*\|\s*[*`\[]*(" + KEY + r")\b"
    needed = synced | set(re.findall(rows, existing))
    missing = needed - set(re.findall(rows, draft_text))
    if (
        missing
        or dest.name not in draft_text
        or "## Session Archive Index" not in draft_text
    ):
        raise ValueError(
            f"Baseline needs the session index entry and keyed rows. Missing keys: {sorted(missing)}"
        )
    moved = {live / name: dest / name for name in ARTIFACTS if (live / name).is_file()}
    targets = dict(moved)
    if all(p in moved or p == draft for p in live.iterdir()):
        targets[live] = dest
    with tempfile.TemporaryDirectory(dir=project, prefix=".tsh-prepare-") as tmp:
        stage = Path(tmp) / "ready"
        stage.mkdir(mode=0o700)
        operations = []

        def write(path, content, previous, mode_source):
            if content == previous:
                return
            numbered = str(len(operations))
            (stage / numbered).write_bytes(content)
            shutil.copymode(mode_source, stage / numbered)
            operations.append(
                {
                    "file": str(path.relative_to(root)),
                    "data": numbered,
                    "before": hashlib.sha256(previous).hexdigest()
                    if previous is not None
                    else None,
                    "after": hashlib.sha256(content).hexdigest(),
                }
            )

        for old, new in moved.items():
            original = old.read_bytes()
            operations.append(
                {
                    "file": str(new.relative_to(root)),
                    "move": str(old.relative_to(root)),
                    "after": hashlib.sha256(original).hexdigest(),
                }
            )
        for old, new in list(moved.items()) + [
            (project / "roadmap.md", project / "roadmap.md")
        ]:
            if old.exists():
                original = old.read_bytes()
                text = relocated_links(original.decode("utf-8"), old, new, targets)
                write(new, text.encode(), original, old)
        write(
            baseline,
            draft.read_bytes(),
            baseline.read_bytes() if baseline.exists() else None,
            baseline if baseline.exists() else draft,
        )
        plan = {
            "destination": str(dest.relative_to(root)),
            "draft": digest(draft),
            "operations": operations,
        }
        (stage / "plan.json").write_text(json.dumps(plan))
        stage.rename(state)


def publish(root, live, dest, state):
    plan = json.loads(checked(root, state / "plan.json").read_text())
    if plan["destination"] != str(dest.relative_to(root)):
        raise ValueError(
            "Another workshop has an unfinished archive. Finish that local closeout first."
        )
    dest.mkdir(parents=True, exist_ok=True)
    for i, op in enumerate(plan["operations"]):
        done = checked(root, state / f"{i}.done")
        if done.exists():
            continue
        target = checked(root, root / op["file"])
        archive_file = target.parent == dest and target.name in ARTIFACTS
        if not archive_file and target not in {
            dest.parents[1] / "task-baseline.md",
            dest.parents[1] / "roadmap.md",
        }:
            raise ValueError(f"Unexpected closeout destination: {target}")
        if "move" in op:
            source = checked(root, root / op["move"])
            if not archive_file or source != live / target.name:
                raise ValueError(f"Unexpected closeout source: {source}")
            if source.exists():
                if target.exists() or digest(source) != op["after"]:
                    raise ValueError(
                        f"Archive input changed or destination is occupied: {source}"
                    )
                source.rename(target)
            elif digest(target) != op["after"]:
                raise ValueError(
                    f"Could not verify previously moved artifact: {target}"
                )
        elif digest(target) != op["after"]:
            if op["data"] != str(i):
                raise ValueError("Unexpected staged data name")
            data = checked(root, state / str(i))
            if digest(target) != op["before"] or digest(data) != op["after"]:
                raise ValueError(f"Concurrent edit or damaged staged data: {target}")
            os.replace(data, target)
        done.touch()
    draft = checked(root, live / DRAFT)
    if draft.exists():
        if digest(draft) != plan["draft"]:
            raise ValueError(f"Baseline draft changed during closeout: {draft}")
        draft.unlink()
    # Detach the finished transaction as a unit before disposing of scratch files.
    with tempfile.TemporaryDirectory(dir=state.parent, prefix=".tsh-finished-") as tmp:
        state.rename(Path(tmp) / "done")
    if live.is_dir() and not any(live.iterdir()):
        live.rmdir()


def close(root, workshop, project_name, day):
    if (
        any(
            not value or value in {".", ".."} or any(c in value for c in "/\\\0")
            for value in (workshop, project_name)
        )
        or workshop == "projects"
    ):
        raise ValueError("Project and workshop names must be single directory names.")
    date.fromisoformat(day)
    root = root.resolve()
    live = checked(root, root / "specifications" / workshop)
    project = checked(root, root / "specifications/projects" / project_name)
    dest = checked(root, project / "sessions" / (day + "-" + workshop))
    state = checked(root, project / ".tsh-closeout-pending")
    project.mkdir(parents=True, exist_ok=True)
    with project_lock(project):
        if not state.exists():
            prepare(root, live, project, dest, state)
        publish(root, live, dest, state)
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workshop", required=True)
    parser.add_argument(
        "--project", help="Defaults to the workshop name, as in the TSH workflow."
    )
    parser.add_argument("--date", default=date.today().isoformat())
    args = parser.parse_args()
    try:
        archived = close(
            Path.cwd(), args.workshop, args.project or args.workshop, args.date
        )
    except (OSError, ValueError) as error:
        parser.exit(1, f"Local archive incomplete: {error}\n")
    print(
        f"Archived {archived} and published {archived.parents[1] / 'task-baseline.md'}"
    )
