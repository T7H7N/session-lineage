"""Deliver and file messages between sibling seat folders."""
import argparse
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re
import sys

from seat_min import CommandIssue, atomic_write, current, locked, move_file, publish_file, read


KINDS = ("request", "check", "reply", "notice")
OUTCOMES = ("applied", "read", "rejected")
FORMAT = "Format: inbox/1"


def slug(value):
    if not re.fullmatch(r"[a-z][a-z0-9-]*", value):
        raise ValueError("Use a lowercase folder or file stem with letters, digits and hyphens.")
    return value


def filename(value):
    if not value.endswith(".md"):
        raise ValueError("Use the full message filename, including .md.")
    slug(value[:-3])
    return value


def line(value):
    if not value.strip() or value.splitlines() != [value]:
        raise ValueError("Expected one nonempty line.")
    return value


def occupant(root):
    _, block, number = current(root)
    if not number:
        raise ValueError("The seat is vacant.")
    return block[2], number


def destination(source, address):
    if address.startswith("@"):
        alias = address[1:]
        matches = []
        for path in source.parent.iterdir():
            if (path / "cockpit.md").is_file():
                _, block, number = current(path)
                if number and block[2] == alias:
                    matches.append(path)
        if len(matches) != 1:
            raise ValueError("Owner address needs exactly one occupied seat.")
        target = matches[0]
    else:
        target = source.parent / slug(address)
    if source.samefile(target):
        raise ValueError("Cannot deliver to the sending seat.")
    return target


@dataclass
class Message:
    title: str
    fields: dict
    body: str

    @property
    def kind(self):
        return self.title.split("]", 1)[0].removeprefix("# [")

    @property
    def digest(self):
        return sha256(self.body.encode("utf-8")).digest()

    def render(self):
        header = [self.title, FORMAT, *(f"{k}: {v}" for k, v in self.fields.items())]
        return "\n".join(header) + "\n\n" + self.body


def load(path):
    parts = re.split(r"\r?\n\r?\n", read(path), maxsplit=1)
    header, body = parts[0], parts[1] if len(parts) == 2 else ""
    lines = header.splitlines()
    if lines[1:2] != [FORMAT]:
        return None  # Older hand-written notes remain available to the seating tool.
    fields = dict(row.split(": ", 1) for row in lines[2:])
    if not {"From", "To"} <= fields.keys() or not body.strip():
        raise ValueError(f"Incomplete message: {path.name}")
    return Message(lines[0], fields, body)


def locations(root, name):
    folder = root / "inbox"
    return folder / filename(name), folder / "closed" / name


def find(root, name):
    paths = [p for p in locations(root, name) if p.exists()]
    if len(paths) != 1:
        raise ValueError(f"Expected one inbox record for {name}.")
    message = load(paths[0])
    if message is None:
        raise ValueError("This operation needs a structured inbox record.")
    return paths[0], message


def origin(reviewer, requester, reply):
    lines = reply.body.splitlines()
    if len(lines) < 2 or not any(row.strip() for row in lines[1:]):
        raise ValueError("Follow the cited filename with the result.")
    name = filename(lines[0])
    _, request = find(reviewer, name)
    if (request.kind not in ("request", "check")
            or request.fields["From"].split()[:1] != [requester.name]
            or request.fields["To"].split()[:1] != [reviewer.name]):
        raise ValueError("The citation must identify a request or check from the reply recipient.")
    return name, request


def send(args):
    source = args.seat.resolve()
    target = destination(source, args.to)
    with locked(source, target):
        path, archive = locations(target, args.name)
        if path.exists() or archive.exists():
            raise ValueError("Filename already delivered.")
        sender = f"{slug(source.name)} {occupant(source)[1]}"
        recipient = f"{slug(target.name)} {occupant(target)[1]}"
        if args.to.startswith("@") and occupant(target)[0] != args.to[1:]:
            raise ValueError("Destination owner changed. Resolve the address again.")
        body = read(args.body_file) if args.body_file else args.body
        if not body.strip():
            raise ValueError("Message body is empty.")
        msg = Message(f"# [{args.kind}] {line(args.title)}", {"From": sender, "To": recipient}, body)
        if args.kind == "reply":
            origin(source, target, msg)
        for folder in (path.parent, archive.parent):
            for candidate in sorted(folder.glob("*.md")):
                prior = load(candidate)
                if prior and prior.digest == msg.digest:
                    original = prior.fields.get("Redelivery", candidate.name)
                    if not args.allow_duplicate:
                        raise ValueError(f"Body already delivered as {original}. Use --allow-duplicate to record receipt.")
                    msg.fields["Redelivery"] = original
                    break
            if "Redelivery" in msg.fields:
                break
        path.parent.mkdir(exist_ok=True)
        publish_file(path, msg.render())
    if "Redelivery" in msg.fields:
        print(f"Redelivery of {original}.", file=sys.stderr)


def file_item(args):
    root = args.seat.resolve()
    with locked(root):
        generation = occupant(root)[1]
        path, message = find(root, args.name)
        active, archive = locations(root, args.name)
        if path != active:
            raise ValueError("Item already closed.")
        if args.command == "hold":
            if "Disposition" in message.fields:
                raise ValueError("Retry the pending close.")
            message.fields["Hold"] = " | ".join(map(line, (args.reason, args.until, args.by)))
            atomic_write(path, message.render())
            return
        if "Redelivery" in message.fields and args.outcome != "read":
            raise ValueError("File a redelivery as read.")
        if message.kind in ("request", "check") and args.outcome == "read" and "Redelivery" not in message.fields:
            raise ValueError("A request or check needs an applied or rejected disposition.")
        disposition = f"{args.outcome} by {root.name} {generation} | {line(args.note)}"
        pending = message.fields.get("Disposition")
        if pending and pending != disposition:
            raise ValueError("Retry with the recorded disposition.")
        archive.parent.mkdir(exist_ok=True)
        previous = read(path)
        lock = root / ".seat-lock"
        atomic_write(lock / "message-name", path.name)
        atomic_write(lock / "message.before", previous)
        message.fields["Disposition"] = disposition
        atomic_write(path, message.render())
        try:
            move_file(path, archive)
        except OSError as move_error:
            try:
                atomic_write(path, previous)
            except OSError as restore_error:
                raise CommandIssue(5, f"Recovery incomplete: {move_error}; restore failed: {restore_error}. "
                                   f"Compare {path}, {archive} and the original in {lock}.") from restore_error
            raise


def trace(args):
    recipient = args.seat.resolve()
    _, reply = find(recipient, args.name)
    if reply.kind != "reply" or reply.fields["To"].split()[0] != recipient.name:
        raise ValueError("Trace starts at a reply in its recipient's inbox.")
    reviewer = recipient.parent / slug(reply.fields["From"].split()[0])
    name, request = origin(reviewer, recipient, reply)
    for label, item_name, msg in (("Reply", args.name, reply), ("Request", name, request)):
        print(f"{label}: {item_name} | {msg.fields['From']} -> {msg.fields['To']}")
        print("Disposition:", msg.fields.get("Disposition", "open"))
        for key in ("Hold", "Redelivery"):
            if key in msg.fields:
                print(f"{key}: {msg.fields[key]}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for operation in ("send", "close", "hold", "trace"):
        cmd = commands.add_parser(operation)
        cmd.add_argument("seat", type=Path)
        if operation == "send":
            cmd.add_argument("to")
        cmd.add_argument("name")
        if operation == "send":
            cmd.add_argument("kind", choices=KINDS)
            cmd.add_argument("title")
            group = cmd.add_mutually_exclusive_group(required=True)
            group.add_argument("--body")
            group.add_argument("--body-file", type=Path)
            cmd.add_argument("--allow-duplicate", action="store_true")
        elif operation == "hold":
            for arg in ("reason", "until", "by"):
                cmd.add_argument("--" + arg, required=True)
        elif operation == "close":
            cmd.add_argument("outcome", choices=OUTCOMES)
            cmd.add_argument("note")
    args = parser.parse_args(argv)
    try:
        {"send": send, "hold": file_item, "close": file_item, "trace": trace}[args.command](args)
    except (ValueError, OSError, CommandIssue) as exc:
        print(exc, file=sys.stderr)
        return exc.code if isinstance(exc, CommandIssue) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
