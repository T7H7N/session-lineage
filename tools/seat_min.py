"""Record one project's owners and verify the files each successor receives."""
import argparse
from contextlib import contextmanager
from datetime import date
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time


HEADER = re.compile(
    r"(?m)^## Current owner\r?\nGeneration: (\d+)\r?\nOwner: ([\w-]+)"
    r"\r?\nStarted: ([\d-]+|pending)(?=\r?$)"
    r"(?:\r?\nNext owner: ([^\r\n]*))?"
)
TABLE = re.compile(r"(?m)^\| Generation \| Opened \| Journal \| State \|\r?\n(?:^\|[^\n]*\n)+")
LOG = re.compile(r"(?m)^## Succession log[ \t]*\r?$")


def read(path):
    return path.read_bytes().decode("utf-8")


def staged_file(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.",
                                     suffix=".part", delete=False) as handle:
        tmp = Path(handle.name)
        try:
            handle.write(value.encode("utf-8"))
            handle.flush()
            os.fsync(handle.fileno())
        except BaseException:
            handle.close()
            tmp.unlink(missing_ok=True)
            raise
    return tmp


def move_file(source, destination, *, replace=False):
    move = source.replace if replace else source.rename
    for attempt in range(4):
        try:
            move(destination)
            return
        except PermissionError as exc:
            if (os.name != "nt" or getattr(exc, "winerror", None) not in (5, 32, 33)
                    or attempt == 3 or not source.exists() or (not replace and destination.exists())):
                raise
            time.sleep(0.05 * (attempt + 1))


def atomic_write(path, value):
    tmp = staged_file(path, value)
    try:
        move_file(tmp, path, replace=True)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


class CommandIssue(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


@contextmanager
def locked(*roots, effect="applied"):
    acquired = []
    failure = None
    try:
        for root in sorted(set(roots)):
            lock = root / ".seat-lock"
            lock.mkdir()
            acquired.append(lock)
        yield
    except KeyboardInterrupt as exc:
        failure = CommandIssue(5, f"Recovery incomplete after interruption. Inspect the records and locks in {acquired}.")
        raise failure from exc
    except BaseException as exc:
        failure = exc
        raise
    finally:
        errors = []
        for lock in reversed(acquired):
            if isinstance(failure, CommandIssue) and failure.code == 5:
                continue  # Preserve the originals and block writers until recovery.
            try:
                for name in ("index.before", "cockpit.before", "journal-name", "message.before", "message-name"):
                    (lock / name).unlink(missing_ok=True)
                lock.rmdir()
            except OSError as exc:
                errors.append(f"{lock}: {exc}")
        if errors:
            applied = failure is None or isinstance(failure, CommandIssue) and failure.code == 3
            status = f"operation {effect}" if applied else "operation refused"
            if failure:
                status += f" ({failure})"
            raise CommandIssue(3 if applied else 4,
                               f"{status}; lock cleanup incomplete: {', '.join(errors)}. "
                               "Inspect the owner, index, journal and inbox before releasing the lock.") from failure


def init(root):
    try:
        root.mkdir()  # Claim the final name exclusively, including on POSIX.
    except FileExistsError as exc:
        raise ValueError(f"Choose a new directory. The destination exists: {root}") from exc
    try:
        with locked(root):
            (root / "lineage").mkdir()
            (root / "inbox" / "closed").mkdir(parents=True)
            atomic_write(root / "lineage/index.md",
                         "# Lineage\n\n| Generation | Opened | Journal | State |\n"
                         "|---|---|---|---|\n\n## Succession log\n")
            atomic_write(root / "cockpit.md",
                         "Read the seating and tenure rules before taking ownership.\n\n"
                         f"# {root.name}\n\n## Current owner\nGeneration: 0\nOwner: vacant\n"
                         "Started: pending\nMethod: re-seat after /clear\nThreshold: 55%\n"
                         "This example uses an adjustable threshold for general work.\n\n"
                         "## Current work\nDescribe the next check and its completion condition.\n\n"
                         "## Owned assets\nNone registered.\n\n## Reading list\n"
                         "Read the entire note, the latest baton, and all open inbox items.\n")
    except OSError as exc:
        raise OSError(f"Initialization stopped in {root}. Inspect the partial folder and its permissions. {exc}") from exc


def current(root):
    note = read(root / "cockpit.md")
    blocks = list(HEADER.finditer(note))
    if len(blocks) != 1:
        raise ValueError("Expected one current-owner block.")
    return note, blocks[0], int(blocks[0][1])


def journal(root, generation):
    return root / "lineage" / f"generation-{generation}.md"


def visible_lines(content):
    """Mask fenced examples and HTML comments without shifting file offsets."""
    fence = None
    comment = False
    for raw in content.splitlines(keepends=True):
        line = raw.rstrip("\r\n")
        ending = raw[len(line):]
        marker = re.match(r"^ {0,3}(\x60{3,}|~{3,})(.*)$", line.removeprefix("\ufeff"))
        if fence or (marker and not comment):
            if not fence:
                fence = marker[1]
            elif marker and marker[1][0] == fence[0] and len(marker[1]) >= len(fence) and not marker[2].strip():
                fence = None
            yield " " * len(line) + ending
            continue
        visible = []
        parts = line
        while parts:
            if comment:
                hidden, end, parts = parts.partition("-->")
                visible.append(" " * (len(hidden) + len(end)))
                comment = not end
            else:
                prefix, begin, parts = parts.partition("<!--")
                visible.append(prefix + " " * len(begin))
                comment = bool(begin)
        yield "".join(visible) + ending


def baton_text(content):
    start = None
    has_body = in_baton = False
    offset = 0
    for visible in visible_lines(content):
        line = visible.rstrip("\r\n")
        if offset == 0:
            line = line.removeprefix("\ufeff")
        if re.fullmatch(r" {0,3}## Baton[ \t]*", line):
            if start is not None:
                raise ValueError("Multiple baton headings in the same journal.")
            start, in_baton = offset, True
        elif re.match(r"^ {0,3}#{1,2}(?:\s|$)", line):
            in_baton = False
        elif in_baton and line.strip():
            has_body = True
        offset += len(visible)
    if start is not None and not has_body:
        raise ValueError("The baton is empty.")
    return content[start:] if start is not None else ""


def baton(root, generation):
    return baton_text(read(journal(root, generation))) if generation else ""


def open_items(root):
    folder = root / "inbox"
    return sorted(p for p in folder.iterdir() if p.name != "closed") if folder.exists() else []


def index_sections(index):
    index = "".join(visible_lines(index))
    tables = list(TABLE.finditer(index))
    logs = list(LOG.finditer(index))
    if len(tables) != 1 or len(logs) != 1 or logs[0].start() < tables[0].end():
        raise ValueError("Expected a lineage table followed by one succession log.")
    events = re.split(r"(?m)^#{1,2} ", index[logs[0].end():], maxsplit=1)[0]
    return tables[0], events


def verify_closed(index, n):
    table, events = index_sections(index)
    rows = table[0].splitlines()[2:]
    matching = [r for r in rows if re.match(rf"^\|\s*{n}\s*\|", r)]
    if (len(matching) != 1 or not re.fullmatch(
            rf"\| {n} \| [^|]+ \| \[Generation {n}\]\(generation-{n}\.md\) \| Closed \|", matching[0])
            or any(row.rstrip().endswith("| In tenure |") for row in rows)):
        raise ValueError(f"Expected one Closed row for generation {n} and no active row.")
    events_found = re.findall(rf"(?m)^- (?:\d{{4}}-\d{{2}}-\d{{2}}\. )?Generation {n} closed(?:\.| with )", events)
    if len(events_found) != 1:
        raise ValueError(f"Expected one close event for generation {n} in the succession log.")


def snapshot(root, n):
    paths = [root / "cockpit.md", root / "lineage/index.md", journal(root, n), *open_items(root)]
    return {p.relative_to(root).as_posix(): read(p) for p in paths}


def render_pack(files, n, handoff, source, state):
    digest = sha256()
    for name, value in sorted(files.items()):
        for field in (name.encode(), value.encode()):
            digest.update(len(field).to_bytes(8, "big") + field)
    chunks = ["# Seat pack", f"Purpose: {state}\nCurrent generation: {n}\nBaton source: {source}\n"
              f"Checkpoint SHA-256: {digest.hexdigest()}", files["cockpit.md"], "# Latest baton",
              handoff or "(No baton yet.)", "# Open inbox"]
    items = [key for key in files if key.startswith("inbox/")]
    for key in items:
        chunks.extend([f"## {Path(key).name}", files[key]])
    if not items:
        chunks.append("(Empty.)")
    return "\n\n".join(chunks) + "\n"


def closed_handoff(files, n):
    handoff = baton_text(files[f"lineage/generation-{n}.md"])
    if not handoff:
        raise ValueError("Write a nonempty '## Baton' in the current journal.")
    verify_closed(files["lineage/index.md"], n)
    return render_pack(files, n, handoff, n, "handoff (closed)")


def pack(root, output, require_closed=False):
    _, _, n = current(root)
    if not n:
        raise ValueError("Seat the initial owner before building a pack.")
    files = snapshot(root, n)
    if require_closed or n == 1 or baton_text(files[f"lineage/generation-{n}.md"]):
        data = closed_handoff(files, n)
    else:
        prior = baton(root, n - 1)
        if not prior:
            raise ValueError("Missing predecessor baton.")
        data = render_pack(files, n, prior, n - 1, "reading copy (in tenure)")
    if output.resolve().is_relative_to(root):
        raise ValueError("Keep generated packs outside the cockpit.")
    publish_file(output, data)


def publish_file(output, data):
    tmp = staged_file(output, data)
    try:
        if os.name == "nt":
            move_file(tmp, output)  # Windows refuses an existing destination.
        else:
            os.link(tmp, output)  # Create the final name only if it is free.
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
    if os.name != "nt":
        try:
            tmp.unlink()
        except OSError as exc:
            raise CommandIssue(3, f"File published at {output}; remove staging file {tmp}: {exc}") from exc


def git_output(root, *args):
    try:
        run = subprocess.run(["git", "--no-optional-locks", "-C", str(root), *args],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    except FileNotFoundError as exc:
        raise ValueError("Git is required. Install Git and make its executable available on PATH.") from exc
    if run.returncode:
        raise ValueError("Could not verify the working tree. Check the repository and Git installation.")
    return run.stdout


def check_close(root, n):
    if not n:
        raise ValueError("Seat the initial owner before closing.")
    files = snapshot(root, n)
    data = closed_handoff(files, n)
    if git_output(root, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--", "."):
        raise ValueError("The cockpit has uncommitted changes.")
    tracked = set(git_output(root, "ls-files", "--cached", "-z", "--", ".").split(b"\0"))
    if any(os.fsencode(key) not in tracked for key in files):
        raise ValueError("A required cockpit file is outside version control.")
    if files != snapshot(root, n):
        raise ValueError("The handoff changed during repository verification. Commit and read a fresh pack.")
    return data


def newline(text):
    return "\r\n" if "\r\n" in text else "\n"


def seat(root, expected, owner, pack_path=None):
    if owner == "vacant" or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", owner):
        raise ValueError("Use a public owner alias beginning with a letter. 'vacant' is reserved.")
    note, block, n = current(root)
    if n != expected:
        raise ValueError(f"Expected generation {expected}, found {n}.")
    if not n and block[2] != "vacant":
        raise ValueError("The initial seat is occupied.")
    if n:
        successor = block[4] if block[4] is not None else block[2]
        if owner != successor:
            raise ValueError(f"The designated owner for this handoff is {successor}.")
        data = check_close(root, n)
        if pack_path is None or pack_path.read_bytes() != data.encode():
            raise ValueError("Supply --pack with the exact current handoff. Build and read a fresh pack.")
    today = date.today().isoformat()
    gen = n + 1
    entry = journal(root, gen)
    index = root / "lineage/index.md"
    prior = read(index)
    if entry.exists() or re.search(rf"(?m)^\|\s*{gen}\s*\|", prior):
        raise ValueError("The next generation already has a record. Inspect the lineage.")
    table, _ = index_sections(prior)
    new_block = newline(note).join(("## Current owner", f"Generation: {gen}", f"Owner: {owner}", f"Started: {today}"))
    row = f"| {gen} | {today} | [Generation {gen}]({entry.name}) | In tenure |" + newline(prior)
    updated = prior[:table.end()] + row + prior[table.end():]
    updated = updated.rstrip("\r\n") + newline(prior) + f"- {today}. Generation {gen} seated by {owner}." + newline(prior)
    lock = root / ".seat-lock"
    atomic_write(lock / "cockpit.before", note)
    atomic_write(lock / "index.before", prior)
    atomic_write(lock / "journal-name", entry.name)
    atomic_write(entry, f"# Generation {gen}\n\n## Seating\nOpened {today} by {owner}.\n\n## Work log\n")
    index_written = False
    try:
        atomic_write(index, updated)
        index_written = True
        atomic_write(root / "cockpit.md", note[:block.start()] + new_block + note[block.end():])
    except OSError as write_error:
        try:
            if index_written:
                atomic_write(index, prior)
            entry.unlink()
        except OSError as restore_error:
            raise CommandIssue(5, f"Recovery incomplete in {root}: {write_error}; restore failed: {restore_error}. "
                               f"Compare the original files in {lock} and the named new journal before retrying.") from restore_error
        raise
    return gen


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("init", "seat", "pack", "close"):
        cmd = commands.add_parser(name)
        cmd.add_argument("root", type=Path)
        if name == "seat":
            cmd.add_argument("--expect", type=int, required=True)
            cmd.add_argument("--owner", required=True)
            cmd.add_argument("--pack", type=Path, help="Pack path relative to the cockpit's parent or absolute.")
        if name == "pack":
            cmd.add_argument("output", type=Path, help="An unused output path outside the cockpit.")
            cmd.add_argument("--handoff", action="store_true", help="Require a closed generation.")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    try:
        if args.command == "init":
            init(root)
            print(f"Created {root.name}.")
        else:
            with locked(root, effect="verified" if args.command == "close" else "applied"):
                if args.command == "seat":
                    path = root.parent / args.pack if args.pack is not None else None
                    message = f"Seated generation {seat(root, args.expect, args.owner, path)}."
                elif args.command == "pack":
                    pack(root, args.output, args.handoff)
                    message = f"Published {args.output}."
                else:
                    data = check_close(root, current(root)[2])
                    message = f"Verified baton, closed index row, close event and committed files. Pack SHA-256: {sha256(data.encode()).hexdigest()}"
            print(message)
    except (OSError, ValueError, CommandIssue) as exc:
        print(exc, file=sys.stderr)
        return exc.code if isinstance(exc, CommandIssue) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
