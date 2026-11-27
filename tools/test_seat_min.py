"""Exercise the CLI parser and real files with controlled Git responses.

Failure matrix
Scenario                       Injected condition             Expected result
Write during seating           Each replacement fails once    Original files, retry succeeds
Duplicate seating              Replay a successful command    One journal and one index row
Seat owned by another alias    Ready baton, wrong claimant    Current owner and files survive
Close without a baton          No handoff in current journal  Refusal before repository lookup
"""
from hashlib import sha256
from contextlib import redirect_stderr, redirect_stdout
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import seat_min as app


class CockpitTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "blog-migration"
        self.status = b""
        self.output = self.base / "handoff.txt"
        self.next_seat = ("seat", "--expect", "1", "--owner", "editor", "--pack", self.output)
        self.tracked = {b"cockpit.md", b"lineage/index.md", b"lineage/generation-1.md"}
        proc = patch.object(app.subprocess, "run", side_effect=self.repository_reply)
        self.runner = proc.start()
        self.addCleanup(proc.stop)
        self.assertEqual(self.cli("init"), 0, self.last_error)
        self.assertEqual(self.cli("seat", "--expect", "0", "--owner", "editor"), 0, self.last_error)

    def repository_reply(self, args, **kwargs):
        self.assertEqual(args[:4], ["git", "--no-optional-locks", "-C", str(self.root.resolve())])
        if args[4:] == ["status", "--porcelain=v1", "-z", "--untracked-files=all", "--", "."]:
            data = self.status
        elif args[4:] == ["ls-files", "--cached", "-z", "--", "."]:
            data = b"\0".join(sorted(self.tracked)) + b"\0"
        else:
            self.fail(f"Unexpected command arguments {args[4:]}")
        return subprocess.CompletedProcess(args, 0, data, b"")

    def cli(self, name, *args):
        errors = io.StringIO()
        stdout = io.StringIO()
        with redirect_stderr(errors), redirect_stdout(stdout):
            result = app.main([name, str(self.root), *map(str, args)])
        self.last_output = stdout.getvalue()
        self.last_error = errors.getvalue()
        return result

    def append(self, body):
        with app.journal(self.root, 1).open("a", encoding="utf-8") as handle:
            handle.write(body)

    def mark_closed(self):
        index = self.root / "lineage/index.md"
        app.atomic_write(index, app.read(index).replace("| In tenure |", "| Closed |") + "- Generation 1 closed.\n")

    def prepare(self):
        self.append("\n## Baton\nInspect the feed.\n")
        self.mark_closed()
        self.assertEqual(self.cli("pack", self.output, "--handoff"), 0, self.last_error)

    def snapshot(self):
        return {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

    def test_two_generations(self):
        note_path = self.root / "cockpit.md"
        previous = note_path.read_bytes().replace(b"\nMethod:", b"\nNext owner: proofreader\nMethod:")
        note_path.write_bytes(previous.replace(b"\n", b"\r\n") + "Caf\u00e9".encode("utf-8"))
        self.append("Finished the inventory.\n\n## Baton\nCheck the redirects.\n\n## After close\nUse the revised list.\n")
        (self.root / "inbox/question.md").write_text("Verify the feed.", encoding="utf-8")
        self.tracked.add(b"inbox/question.md")
        (self.root / "inbox/closed/old.md").write_text("Archived item", encoding="utf-8")
        self.mark_closed()
        out = self.base / "first.txt"
        self.assertEqual(self.cli("pack", out), 0)
        contents = app.read(out)
        self.assertIn(note_path.read_bytes(), out.read_bytes())
        self.assertIn(app.read(app.journal(self.root, 1)).split("## Baton", 1)[1], contents)
        self.assertIn("Use the revised list.", contents)
        self.assertIn("Verify the feed.", contents)
        self.assertNotIn("Finished the inventory.", contents)
        self.assertNotIn("Archived item", contents)
        self.assertEqual(self.cli("close"), 0)
        self.assertEqual(self.cli("seat", "--expect", "1", "--owner", "proofreader", "--pack", out), 0)
        note, _, generation = app.current(self.root)
        self.assertIn("Owner: proofreader", note)
        self.assertNotIn("Next owner:", note)
        self.assertEqual(generation, 2)
        self.assertTrue(app.journal(self.root, 2).is_file())
        self.assertEqual(app.read(self.root / "lineage/index.md").count("| 2 |"), 1)
        out = self.base / "second.txt"
        self.assertEqual(self.cli("pack", out), 0)
        self.assertIn("Check the redirects.", app.read(out))
        self.assertEqual(self.cli("close"), 1)
        self.assertEqual(self.cli("seat", "--expect", "1", "--owner", "editor"), 1)

    def test_missing_empty_quoted_and_duplicate_batons(self):
        self.assertEqual(self.cli("close"), 1)
        self.append("\n~~~md\n## Baton\nExample only.\n~~~\n")
        self.assertEqual(self.cli("close"), 1)
        self.append("\n## Baton\n\n## After close\nLate arrival.\n")
        self.assertEqual(self.cli("close"), 1)
        self.append("\n## Baton\nSecond copy.\n")
        self.assertEqual(self.cli("close"), 1)
        self.runner.assert_not_called()

    def test_dirty_untracked_and_unverifiable(self):
        self.append("\n## Baton\nCheck the page titles.\n")
        self.mark_closed()
        for record in (b" M cockpit.md\0", b"M  cockpit.md\0", b"?? inbox/new.md\0"):
            self.status = record
            self.assertEqual(self.cli("close"), 1)
            self.assertEqual(self.cli("seat", "--expect", "1", "--owner", "editor"), 1)
        self.status = b""
        self.tracked.remove(b"cockpit.md")
        self.assertEqual(self.cli("close"), 1)
        self.runner.side_effect = FileNotFoundError("missing executable")
        self.assertEqual(self.cli("close"), 1)
        self.assertIn("Install Git", self.last_error)
        self.runner.side_effect = None
        self.runner.return_value = subprocess.CompletedProcess([], 128, b"", b"unavailable")
        self.assertEqual(self.cli("close"), 1)

    def test_no_overwrites(self):
        self.assertEqual(self.cli("init"), 1)
        destination = self.base / "another-seat"
        mkdir = Path.mkdir
        def compete(path, *args, **kwargs):
            if path == destination:
                mkdir(path)
            return mkdir(path, *args, **kwargs)

        with patch.object(Path, "mkdir", compete), self.assertRaisesRegex(ValueError, "destination exists"):
            app.init(destination)
        self.assertEqual(list(destination.iterdir()), [])
        if os.name == "nt":
            target = self.base / "preview.txt"
            target.write_bytes(b"original")
            denied = PermissionError("temporary sharing failure")
            denied.winerror = 5
            replace = Path.replace
            def retry(source, dest):
                if move.call_count == 1:
                    raise denied
                return replace(source, dest)
            with patch.object(Path, "replace", autospec=True, side_effect=retry) as move:
                app.atomic_write(target, "updated")
            self.assertEqual(move.call_count, 2)
            with patch.object(Path, "replace", side_effect=denied) as move:
                with self.assertRaises(PermissionError):
                    app.atomic_write(target, "unpublished")
            self.assertEqual(move.call_count, 4)
            self.assertEqual(target.read_bytes(), b"updated")
        partial = self.base / "partial-init"
        with patch.object(app, "atomic_write", side_effect=PermissionError("write denied")):
            with self.assertRaisesRegex(OSError, "Initialization stopped in .*partial-init"):
                app.init(partial)
        self.assertFalse((partial / "cockpit.md").exists())
        self.prepare()
        out = self.base / "existing"
        out.write_bytes(b"keep")
        self.assertEqual(self.cli("pack", out), 1)
        self.assertEqual(out.read_bytes(), b"keep")
        self.assertEqual(self.cli("pack", self.root / "accidental.txt"), 1)
        (self.root / ".seat-lock").mkdir()
        self.assertEqual(self.cli("pack", self.base / "blocked"), 1)

    def test_duplicate_seating(self):
        self.prepare()
        args = self.next_seat
        self.assertEqual(self.cli(*args), 0)
        index = app.read(self.root / "lineage/index.md")
        self.assertEqual(index.count("| 2 |"), 1)
        self.assertEqual(index.count("Generation 2 seated by editor."), 1)
        self.assertTrue(app.journal(self.root, 2).is_file())
        before = self.snapshot()
        self.assertEqual(self.cli(*args), 1)
        self.assertIn("Expected generation 1, found 2", self.last_error)
        self.assertEqual(self.snapshot(), before)

    def test_occupied_seat(self):
        self.prepare()
        self.assertEqual(self.cli("close"), 0)
        before = self.snapshot()
        self.assertEqual(self.cli("seat", "--expect", "1", "--owner", "visitor"), 1)
        self.assertIn("designated owner", self.last_error)
        self.assertEqual(self.snapshot(), before)
        note = self.root / "cockpit.md"
        note.write_bytes(note.read_bytes().replace(b"\nMethod:", b"\nNext owner: reviewer\nMethod:"))
        nominated = self.snapshot()
        self.assertEqual(self.cli("seat", "--expect", "1", "--owner", "editor"), 1)
        self.assertIn("designated owner for this handoff is reviewer", self.last_error)
        self.assertEqual(self.snapshot(), nominated)

    def test_close_without_baton(self):
        before = self.snapshot()
        self.assertEqual(self.cli("close"), 1)
        self.assertIn("nonempty '## Baton'", self.last_error)
        self.runner.assert_not_called()
        self.assertEqual(self.snapshot(), before)

    def test_write_failure_preserves_previous_generation(self):
        self.prepare()
        note = self.root / "cockpit.md"
        index = self.root / "lineage/index.md"
        before = self.snapshot()
        replace = Path.replace
        for target in (app.journal(self.root, 2), index, note):
            with self.subTest(target=target.name):
                def fail_publish(source, destination):
                    if destination == target:
                        raise OSError("injected publication failure")
                    return replace(source, destination)

                with patch.object(Path, "replace", fail_publish):
                    self.assertEqual(self.cli(*self.next_seat), 1)
                    self.assertIn("injected publication failure", self.last_error)
                self.assertEqual(self.snapshot(), before)
                self.assertFalse((self.root / ".seat-lock").exists())
        self.assertEqual(self.cli(*self.next_seat), 0, self.last_error)

    def test_incomplete_recovery_retains_originals(self):
        self.prepare()
        before = self.snapshot()
        index = self.root / "lineage/index.md"
        note = self.root / "cockpit.md"
        replace = Path.replace
        writes = 0

        def fail(source, destination):
            nonlocal writes
            if destination == index:
                writes += 1
                if writes == 2:
                    raise OSError("index rollback failed")
            if destination == note:
                raise OSError("owner publication failed")
            return replace(source, destination)

        with patch.object(Path, "replace", fail):
            self.assertEqual(self.cli(*self.next_seat), 5)
        self.assertIn("Recovery incomplete", self.last_error)
        self.assertIn("owner publication failed", self.last_error)
        self.assertIn("index rollback failed", self.last_error)
        self.assertEqual(self.last_output, "")
        lock = self.root / ".seat-lock"
        self.assertEqual((lock / "index.before").read_bytes(), before[index.relative_to(self.root)])
        self.assertEqual((lock / "cockpit.before").read_bytes(), note.read_bytes())
        self.assertIn(b"| 2 |", index.read_bytes())
        self.assertTrue((index.parent / app.read(lock / "journal-name")).is_file())
        self.assertEqual(self.cli(*self.next_seat), 1)

    def test_stale_pack_after_addendum(self):
        self.prepare()
        self.assertEqual(self.cli("close"), 0)
        before = self.output.read_bytes()
        self.append("\n## Addendum\nUse the replacement preview.\n")
        self.assertEqual(self.cli("close"), 0)
        self.assertEqual(self.cli(*self.next_seat), 1)
        self.assertIn("fresh pack", self.last_error)
        self.assertEqual(app.current(self.root)[2], 1)
        fresh = self.base / "revised.txt"
        self.assertEqual(self.cli("pack", fresh), 0)
        self.assertEqual(self.cli("close"), 0)
        self.assertIn(sha256(fresh.read_bytes()).hexdigest(), self.last_output)
        damaged = self.base / "damaged.txt"
        damaged.write_bytes(fresh.read_bytes()[:-1])
        self.assertEqual(self.cli(*self.next_seat[:-1], damaged), 1)
        self.assertIn("fresh pack", self.last_error)
        self.assertNotEqual(fresh.read_bytes(), before)
        self.assertIn(b"replacement preview", fresh.read_bytes())
        self.assertEqual(self.cli(*self.next_seat[:-1], fresh), 0)

    def test_closed_row_and_event_required(self):
        self.prepare()
        index = self.root / "lineage/index.md"
        closed = app.read(index)
        for broken in (closed.replace("| Closed |", "| In tenure |"),
                       closed.replace("- Generation 1 closed.", "- Generation 2 closed."),
                       closed + "- Generation 1 closed.\n",
                       closed.replace("- Generation 1 closed.", "<!--\n- Generation 1 closed.\n-->"),
                       closed.replace("- Generation 1 closed.", "~~~\n- Generation 1 closed.\n~~~"),
                       closed.replace("## Succession log", "## History"),
                       closed.replace("](generation-1.md)", "](generation-9.md)")):
            app.atomic_write(index, broken)
            for args in (("close",), self.next_seat):
                self.assertEqual(self.cli(*args), 1)
                self.assertNotIn("fresh pack", self.last_error)
            self.assertEqual(app.current(self.root)[2], 1)
        self.runner.assert_not_called()

    def test_lock_cleanup_reports_applied_state(self):
        self.prepare()
        rmdir = Path.rmdir

        def deny(path):
            if path == self.root / ".seat-lock":
                raise PermissionError("injected cleanup failure")
            return rmdir(path)

        with patch.object(Path, "rmdir", deny):
            self.assertEqual(self.cli("seat", "--expect", "4", "--owner", "editor"), 4)
            self.assertIn("operation refused", self.last_error)
            self.assertEqual(app.current(self.root)[2], 1)
            rmdir(self.root / ".seat-lock")
            self.assertEqual(self.cli(*self.next_seat), 3)
        self.assertEqual(self.last_output, "")
        self.assertIn("operation applied", self.last_error)
        self.assertIn("lock cleanup incomplete", self.last_error)
        self.assertEqual(app.current(self.root)[2], 2)
        self.assertTrue((self.root / ".seat-lock").is_dir())

    def test_interrupted_pack_never_claims_final_name(self):
        self.prepare()
        final = self.base / "interrupted.txt"
        program = """
import os, sys
from unittest.mock import patch
import seat_min
def crash(descriptor):
    os.ftruncate(descriptor, 13)
    os._exit(73)
with patch.object(seat_min.os, 'fsync', crash):
    sys.exit(seat_min.main(['pack', *sys.argv[1:]]))
"""
        with subprocess.Popen([sys.executable, "-B", "-c", program, str(self.root), str(final)],
                              cwd=Path(app.__file__).parent) as child:
            self.assertEqual(child.wait(timeout=15), 73)
        self.assertFalse(final.exists())
        part, = final.parent.glob(".interrupted.txt.*.part")
        self.assertEqual(part.stat().st_size, 13)
        (self.root / ".seat-lock").rmdir()
        self.assertEqual(self.cli("pack", final), 0)
        self.assertEqual(final.read_bytes(), self.output.read_bytes())
        self.assertEqual(self.cli("pack", final), 1)
        self.assertEqual(final.read_bytes(), self.output.read_bytes())

    def test_inbox_change_during_verification(self):
        item = self.root / "inbox/request.md"
        item.write_bytes(b"Original.\n")
        self.tracked.add(b"inbox/request.md")
        self.prepare()
        def race(args, **kwargs):
            result = self.repository_reply(args, **kwargs)
            if args[4] == "status":
                item.write_bytes(b"New content.\n")
            return result
        self.runner.side_effect = race
        self.assertEqual(self.cli(*self.next_seat), 1)
        self.assertIn("changed during", self.last_error)
        self.assertEqual(app.current(self.root)[2], 1)

    def test_visible_baton_and_line_endings(self):
        self.mark_closed()
        record = app.journal(self.root, 1)
        for content in ("<!--\n## Baton\nHidden.\n-->\n", "## Baton\n<!-- Hidden -->\n"):
            app.atomic_write(record, content)
            self.assertEqual(self.cli("close"), 1)
        app.atomic_write(record, "\ufeff ## Baton\r\nInspect the preview.\r\n")
        paths = [self.root / "cockpit.md", self.root / "lineage/index.md"]
        for path in paths:
            path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(self.cli("close"), 0, self.last_error)
        self.assertEqual(self.cli("pack", self.output), 0)
        self.assertIn(record.read_bytes(), self.output.read_bytes())
        self.assertEqual(self.cli(*self.next_seat), 0)
        for path in paths:
            self.assertNotIn(b"\n", path.read_bytes().replace(b"\r\n", b""))

    def test_reading_copy_and_handoff(self):
        self.assertEqual(self.cli("pack", self.output), 1)
        self.assertFalse(self.output.exists())
        self.prepare()
        self.assertEqual(self.cli(*self.next_seat), 0)
        review = self.base / "reading.txt"
        self.assertEqual(self.cli("pack", review, "--handoff"), 1)
        self.assertEqual(self.cli("pack", review), 0)
        self.assertIn("reading copy (in tenure)\nCurrent generation: 2\nBaton source: 1", app.read(review))


if __name__ == "__main__":
    unittest.main()
