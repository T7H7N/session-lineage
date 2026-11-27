"""Replay the fictional migration in a new folder under your own repository."""
import argparse
from datetime import date
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import seat_min


class StoryDate(date):
    day_in_story = 7

    @classmethod
    def today(cls):
        return cls(2032, 4, cls.day_in_story)


def replay(base, checkpoint):
    base = base.resolve()
    root = base / "blog-migration"
    before = base / "incoming-pack.txt"
    after = base / "seat-pack.txt"
    article = base / "article-handoff.txt"
    if not base.is_dir() or any(p.exists() for p in (root, article, before, after)):
        raise ValueError("Choose an existing destination with all output names free.")

    def cli(command, *args):
        argv = [command, str(root), *map(str, args)]
        if seat_min.main(argv):
            raise RuntimeError(f"Command failed: {command}")

    def append(path, body):
        with path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(body)

    def close_record(number, body):
        append(seat_min.journal(root, number), body)
        index = root / "lineage/index.md"
        text = seat_min.read(index).replace("| In tenure |", "| Closed |")
        seat_min.atomic_write(index, text + f"- {StoryDate.today()}. Generation {number} closed. Feed request stays open.\n")
        checkpoint(root)
        cli("close")

    def read_handoff(output, generation):
        cli("pack", output, "--handoff")
        packed = seat_min.read(output)
        if seat_min.read(root / "cockpit.md") not in packed or seat_min.baton(root, generation) not in packed:
            raise ValueError("The handoff must contain the entire working note and the outgoing baton.")
        return packed

    with patch.object(seat_min, "date", StoryDate):
        StoryDate.day_in_story = 7
        cli("init")
        cli("seat", "--expect", 0, "--owner", "editor")
        note = root / "cockpit.md"
        text = seat_min.read(note).replace(
            "Describe the next check and its completion condition.",
            "Twelve article paths have matching destinations. Check both feed spellings.\n"
            "Only the operator can switch the public address.")
        text = text.replace("# blog-migration", "# Blog migration").replace(
            "## Current work",
            "## Purpose and boundary\nMove a fictional garden blog to a static site while preserving "
            "its published addresses. This seat owns the inventory, redirect checks and preview notes.\n\n"
            "## Current work").replace("None registered.",
            "The editor maintains the manual redirect checklist. There are no scheduled jobs. "
            "The preview stays private until the operator authorizes the switch.")
        seat_min.atomic_write(note, text + "\n## Folder map\n"
                              "Read the [lineage index](lineage/index.md) for journals and events. "
                              "Open requests live under `inbox/` and dispositions under `inbox/closed/`.\n")
        item = root / "inbox/feed-check.md"
        seat_min.atomic_write(item,
            "# [Request] Verify both feed spellings\n\n"
            "Record the initial status, redirect count and final media type for each path.\n"
            "Pass if both reach an Atom feed with at most one redirect.\n")
        StoryDate.day_in_story = 8
        close_record(1,
            "\nMatched twelve article paths in the fictional preview. Two headings changed but the old "
            "article paths still resolve. A page check does not exercise a feed reader. "
            "No jobs remain.\n\n"
            "## Baton\nPrepare the feed verification rows and obtain the preview responses.\n\n"
            "## After close\nInclude the spelling with a trailing slash.\n")
        StoryDate.day_in_story = 9
        read_handoff(article, 1)
        cli("seat", "--expect", 1, "--owner", "editor", "--pack", article)
        append(item, "\nAcknowledged by generation 2. Held until the preview response rows arrive.\n"
                     "\nFixture supplied at handoff (initial status, redirects, final media type)\n\n"
                     "| Path | Initial | Redirects | Final type |\n|---|---:|---:|---|\n"
                     "| /feed | 301 | 1 | application/atom+xml |\n"
                     "| /feed/ | 200 | 0 | application/atom+xml |\n")
        close_record(2,
            "\nPrepared both verification rows and acknowledged the request. At the end of this "
            "unit the fictional usage reading was 57%, above the example 55% "
            "threshold for general work. No jobs need this context. The supplied rows are "
            "ready for the next owner to assess.\n\n## Baton\nRead the open feed request. "
            "Compare both supplied rows with its pass condition, record the result and file the request.\n"
            "Leave the public address unchanged pending the operator's decision.\n")
        StoryDate.day_in_story = 10
        incoming = read_handoff(before, 2)
        cli("seat", "--expect", 2, "--owner", "editor", "--pack", before)
        request = incoming.split("# Open inbox\n\n## feed-check.md\n\n", 1)[1]
        observations = {}
        for line in request.splitlines():
            if line.startswith("| /feed"):
                path, initial, redirects, media = (field.strip() for field in line.strip("|").split("|"))
                observations[path] = (int(redirects), media)
        if set(observations) != {"/feed", "/feed/"} or not all(
            0 <= count <= 1 and media == "application/atom+xml" for count, media in observations.values()
        ):
            raise ValueError("Both preview rows must meet the request before it can be filed.")
        append(item, "\nApplied by generation 3. Both rows end in an Atom feed. The redirect "
                     "counts of one and zero both pass. Switch approval stays with the operator.\n")
        item.rename(root / "inbox/closed" / item.name)
        append(seat_min.journal(root, 3),
               "\nRead the entire cockpit, the generation 2 baton and the open feed request. "
               "Checked both fictional responses against the stated limit and filed the "
               "[disposition](../inbox/closed/feed-check.md). Awaiting switch approval.\n")
        seat_min.atomic_write(note, seat_min.read(note).replace(
            "Check both feed spellings.", "Both feed spellings passed. The request is filed."))
        cli("pack", after)


def manual_checkpoint(root):
    input(f"Commit all changes under {root} with your repository client, then press Enter. ")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    replay(args.destination.resolve(), manual_checkpoint)
