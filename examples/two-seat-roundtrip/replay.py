"""Replay two handoffs and one review in a new destination."""
import argparse
from contextlib import redirect_stdout
from datetime import date
import io
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import inbox_min
import seat_min


class StoryDate(date):
    @classmethod
    def today(cls):
        return cls(2032, 5, 12)


def tree(root):
    return {p.relative_to(root).as_posix(): p.read_bytes()
            for p in root.rglob("*") if p.is_file()}


def cli(app, *args):
    if app.main(list(map(str, args))):
        raise ValueError(f"{args[0]} failed.")


def replay(base):
    base = base.resolve()
    base.mkdir()  # Refuse to replace any previous run.
    docs, audit = base / "docs-site", base / "link-audit"
    snapshots = {}

    def repository(root, *args):
        files = snapshots[root]
        if args == ("status", "--porcelain=v1", "-z", "--untracked-files=all", "--", "."):
            return b"" if tree(root) == files else b"changed"
        if args == ("ls-files", "--cached", "-z", "--", "."):
            return b"\0".join(p.encode() for p in files) + b"\0"
        raise AssertionError(args)

    def seat(cmd, root, *args):
        cli(seat_min, cmd, root, *args)

    def inbox(*args):
        cli(inbox_min, *args)

    def append(path, body):
        seat_min.atomic_write(path, seat_min.read(path) + body)

    request, followup = "guide-links.md", "guide-anchors.md"
    reply, copy = "guide-result.md", "late-copy.md"
    result = "The guide link resolves to the installation page."
    with patch.object(seat_min, "date", StoryDate), patch.object(seat_min, "git_output", repository):
        for root, owner in ((docs, "writer"), (audit, "reviewer")):
            seat("init", root)
            seat("seat", root, "--expect", 0, "--owner", owner)
        inbox("send", docs, audit.name, request, "request", "Review the guide link",
              "--body", "Check the destination of the guide link before publication.")
        inbox("hold", audit, request, "--reason", "Result awaits review",
              "--until", "Successor checks the recorded destination", "--by", "link-audit")
        for root, new_owner, baton in (
            (docs, "publisher", f"Await the reply to {request}. Keep the anchor review separate."),
            (audit, "checker", f"Return the recorded observation for {request}.\n{result}"),
        ):
            note = root / "cockpit.md"
            work = baton.splitlines()[0]
            text = seat_min.read(note).replace("Describe the next check and its completion condition.", work)
            seat_min.atomic_write(note, text.replace("\nMethod:", f"\nNext owner: {new_owner}\nMethod:"))
            append(seat_min.journal(root, 1), "\n## Baton\n" + baton + "\n")
            index = root / "lineage/index.md"
            seat_min.atomic_write(index, seat_min.read(index).replace("| In tenure |", "| Closed |")
                                  + "- Generation 1 closed with the guide review outstanding.\n")
            snapshots[root] = tree(root)
            seat("close", root)
            pack = base / f"{root.name}-handoff.txt"
            seat("pack", root, pack, "--handoff")
            contents = seat_min.read(pack)
            if baton not in contents or seat_min.read(note) not in contents:
                raise ValueError("Incomplete handoff.")
            seat("seat", root, "--expect", 1, "--owner", new_owner, "--pack", pack)
        inbox("send", docs, audit.name, followup, "check", "Review guide anchors",
              "--body", "Check the section anchors on the same installation page.")
        observation = seat_min.baton(audit, 1).splitlines()[-1]
        payload = request + "\n" + observation + "\n"
        inbox("send", audit, docs.name, reply, "reply", "Guide destination", "--body", payload)
        inbox("close", audit, request, "applied", f"Returned the recorded observation in {reply}.")
        _, answer = inbox_min.find(docs, reply)
        cited, original = inbox_min.origin(audit, docs, answer)
        if (cited, original.fields["From"], answer.body.splitlines()[1]) != (request, "docs-site 1", result):
            raise ValueError("The reply must satisfy the outgoing owner's link review.")
        working_note = docs / "cockpit.md"
        outgoing = seat_min.baton(docs, 1).splitlines()[1]
        seat_min.atomic_write(working_note, seat_min.read(working_note).replace(outgoing,
                              result + f" Await the anchor review in {followup}."))
        inbox("close", docs, reply, "applied", "Recorded the guide destination in the working note.")
        inbox("send", audit, docs.name, copy, "reply", "Late guide result", "--body", payload,
              "--allow-duplicate")
        inbox("close", docs, copy, "read", "Redelivery of the filed guide result.")
        append(seat_min.journal(docs, 2), f"\nFiled {reply} against {request}. Read {copy} as a redelivery.\n")
        append(seat_min.journal(audit, 2), f"\nAnswered {request} in {reply}. {followup} remains open.\n")
        working_note = audit / "cockpit.md"
        outgoing = seat_min.baton(audit, 1).splitlines()[1]
        seat_min.atomic_write(working_note, seat_min.read(working_note).replace(outgoing,
                              f"Check the guide anchors requested in {followup}."))
        trace = io.StringIO()
        with redirect_stdout(trace):
            inbox("trace", docs, reply)
            inbox("trace", docs, copy)
        seat_min.atomic_write(base / "trace.txt", trace.getvalue())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    replay(parser.parse_args().destination.resolve())
