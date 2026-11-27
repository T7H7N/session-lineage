"""Exercise the inbox commands in temporary seat folders."""
from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import inbox_min
import seat_min

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/two-seat-roundtrip"
sys.path.insert(0, str(EXAMPLE))
import replay


class InboxTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.writer = self.seat("docs-site", "writer")
        self.review = self.seat("link-audit", "reviewer")

    def seat(self, folder, owner):
        root = self.base / folder
        with redirect_stdout(io.StringIO()):
            replay.cli(seat_min, "init", root)
            replay.cli(seat_min, "seat", root, "--expect", 0, "--owner", owner)
        return root

    def invoke(self, *args, error=None):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = inbox_min.main(list(map(str, args)))
        self.assertEqual(rc, int(error is not None), err.getvalue())
        if error:
            self.assertIn(error, err.getvalue())
        return out.getvalue()

    def request(self, name="review.md", body="Review the guide."):
        self.invoke("send", self.writer, self.review.name, name, "request", "Guide", "--body", body)

    def reply(self, name, *options, error=None):
        self.invoke("send", self.review, self.writer.name, name, "reply", "Guide result",
                    "--body", "review.md\nThe link resolves.", *options, error=error)

    def story(self):
        root = self.base / "story"
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            replay.replay(root)
        return root

    def test_late_reply_traces_across_both_handoffs(self):
        root = self.story()
        for folder, old, new in (("docs-site", "writer", "publisher"), ("link-audit", "reviewer", "checker")):
            self.assertIn(f"by {old}.", seat_min.read(seat_min.journal(root / folder, 1)))
            self.assertIn(f"by {new}.", seat_min.read(seat_min.journal(root / folder, 2)))
            self.assertEqual(seat_min.current(root / folder)[2], 2)
        output = self.invoke("trace", root / "docs-site", "guide-result.md")
        self.assertIn("Request: guide-links.md | docs-site 1 -> link-audit 1", output)
        self.assertIn("Reply: guide-result.md | link-audit 2 -> docs-site 2", output)
        self.assertIn("Disposition: applied by docs-site 2", output)
        self.assertIn("Disposition: applied by link-audit 2", output)
        self.assertIn("The guide link resolves", seat_min.read(root / "docs-site/cockpit.md"))

    def test_filename_reuse_preserves_state(self):
        self.request()
        self.reply("answer.md")
        for archived in (False, True):
            if archived:
                self.invoke("close", self.writer, "answer.md", "applied", "Updated the guide.")
            before = replay.tree(self.base)
            self.reply("answer.md", "--allow-duplicate", error="Filename already delivered")
            self.assertEqual(before, replay.tree(self.base))

    def test_followup_stays_open_through_redelivery(self):
        snapshots = []
        run = inbox_min.main

        def observe(args):
            rc = run(args)
            if snapshots or "guide-anchors.md" in args:
                root = self.base / "story/link-audit"
                path, msg = inbox_min.find(root, "guide-anchors.md")
                self.assertEqual(path.parent, root / "inbox")
                self.assertNotIn("Disposition", msg.fields)
                snapshots.append(path.read_bytes())
            return rc

        with patch.object(inbox_min, "main", observe):
            self.story()
        self.assertGreaterEqual(len(snapshots), 6)
        self.assertEqual(len(set(snapshots)), 1)

    def test_self_delivery_refused(self):
        before = replay.tree(self.base)
        for address in (self.review.name, "@reviewer"):
            self.invoke("send", self.review, address, "extra.md", "notice", "Extra",
                        "--body", "Additional detail.", error="sending seat")
        self.assertEqual(before, replay.tree(self.base))

    def test_ambiguous_owner_refused(self):
        self.seat("copy-desk", "reviewer")
        before = replay.tree(self.base)
        self.invoke("send", self.writer, "@reviewer", "extra.md", "notice", "Extra",
                    "--body", "Additional detail.", error="exactly one occupied seat")
        self.assertEqual(before, replay.tree(self.base))

    def test_renamed_body_can_only_be_read(self):
        self.request()
        self.reply("answer.md")
        for archived in (False, True):
            if archived:
                self.invoke("close", self.writer, "answer.md", "applied", "Updated the guide.")
            before = replay.tree(self.base)
            self.reply("copy.md", error="Body already delivered as answer.md")
            self.assertEqual(before, replay.tree(self.base))
        self.reply("copy.md", "--allow-duplicate")
        for outcome in ("applied", "rejected"):
            self.invoke("close", self.writer, "copy.md", outcome, "Handle again.", error="as read")
        self.invoke("close", self.writer, "copy.md", "read", "Late arrival.")
        trace = self.invoke("trace", self.writer, "copy.md")
        self.assertIn("Redelivery: answer.md", trace)
        self.assertIn("Disposition: read", trace)
        closed = self.writer / "inbox/closed"
        self.assertEqual(sum(inbox_min.load(p).fields["Disposition"].startswith("applied ")
                             for p in closed.iterdir()), 1)

    def test_close_scope_is_one_named_request(self):
        self.request()
        self.request("anchors.md", "Check the anchors in the same guide.")
        self.invoke("close", self.review, "review.md", "applied", "Returned the link observation.")
        before = replay.tree(self.base)
        self.invoke("close", self.review, "review.md", "applied", "Again.", error="already closed")
        self.assertEqual(before, replay.tree(self.base))
        self.assertEqual([p.name for p in (self.review / "inbox/closed").iterdir()], ["review.md"])
        self.assertTrue((self.review / "inbox/anchors.md").is_file())

    def test_hold_and_rejection_keep_evidence(self):
        self.request()
        self.invoke("hold", self.review, "review.md", "--reason", "Missing target",
                    "--until", "A target is supplied", "--by", "writer")
        self.reply("answer.md")
        trace = self.invoke("trace", self.writer, "answer.md")
        self.assertIn("Hold: Missing target | A target is supplied | writer", trace)
        self.assertIn("Disposition: open", trace)
        self.invoke("close", self.review, "review.md", "read", "Seen.", error="applied or rejected")
        self.invoke("close", self.review, "review.md", "rejected", "Target withdrawn.")
        self.assertIn("rejected by link-audit 1 | Target withdrawn.",
                      self.invoke("trace", self.writer, "answer.md"))

    def test_citation_must_name_a_request_from_recipient(self):
        self.request()
        third = self.seat("copy-desk", "editor")
        for target, citation in ((third, "review.md"), (self.writer, "../review.md"),
                                 (self.writer, "unknown.md")):
            before = replay.tree(self.base)
            self.invoke("send", self.review, target.name, "answer.md", "reply", "Answer",
                        "--body", citation + "\nObservation.", error={
                            "review.md": "reply recipient", "../review.md": "stem",
                            "unknown.md": "Expected one inbox record"}[citation])
            self.assertEqual(before, replay.tree(self.base))

    def test_published_roundtrip_replays_byte_for_byte(self):
        self.assertEqual(replay.tree(EXAMPLE / "record"), replay.tree(self.story()))

    def test_body_file_identity_survives_hold_and_filing(self):
        body = self.base / "body.txt"
        raw = b"One\r\nTwo\r\n"
        body.write_bytes(raw)
        self.invoke("send", self.writer, "@reviewer", "note.md", "notice", "Observation",
                    "--body-file", body)
        note = self.review / "inbox/note.md"
        header, payload = note.read_bytes().split(b"\n\n", 1)
        note.write_bytes(header.replace(b"\n", b"\r\n") + b"\r\n\r\n" + payload)
        self.invoke("hold", self.review, "note.md", "--reason", "Await reading",
                    "--until", "Next review", "--by", "reviewer")
        self.invoke("close", self.review, "note.md", "read", "Recorded the observation.")
        self.assertEqual(inbox_min.find(self.review, "note.md")[1].body.encode(), raw)
        self.invoke("send", self.writer, self.review.name, "again.md", "notice", "Again",
                    "--body-file", body, error="Body already delivered")
        body.write_bytes(raw.replace(b"\r\n", b"\n"))
        self.invoke("send", self.writer, self.review.name, "edited.md", "notice", "Edited",
                    "--body-file", body)

    def test_archive_move_failure_can_be_retried(self):
        self.request()
        before = replay.tree(self.base)
        with patch.object(Path, "rename", side_effect=OSError("archive unavailable")):
            self.invoke("close", self.review, "review.md", "rejected", "Target withdrawn.",
                        error="archive unavailable")
        self.assertEqual(before, replay.tree(self.base))
        self.invoke("close", self.review, "review.md", "rejected", "Target withdrawn.")
        self.assertTrue((self.review / "inbox/closed/review.md").is_file())

    def test_archive_recovery_retains_message(self):
        self.request()
        path = self.review / "inbox/review.md"
        before = path.read_bytes()
        write = inbox_min.atomic_write
        writes = 0
        def fail_restore(target, value):
            nonlocal writes
            if target == path:
                writes += 1
                if writes == 2:
                    raise OSError("restore failed")
            write(target, value)
        err = io.StringIO()
        with patch.object(Path, "rename", side_effect=OSError("archive unavailable")), \
                patch.object(inbox_min, "atomic_write", fail_restore), redirect_stderr(err):
            self.assertEqual(inbox_min.main(["close", str(self.review), path.name, "rejected", "Withdrawn."]), 5)
        self.assertIn("Recovery incomplete", err.getvalue())
        lock = self.review / ".seat-lock"
        self.assertEqual((lock / "message.before").read_bytes(), before)
        self.assertEqual((lock / "message-name").read_text(), path.name)
        self.assertIn(b"Disposition: rejected", path.read_bytes())
        self.assertFalse((path.parent / "closed" / path.name).exists())

    def test_delivery_cleanup_and_contention(self):
        lock = self.review / ".seat-lock"
        lock.mkdir()
        self.invoke("send", self.writer, self.review.name, "news.md", "notice", "News",
                    "--body", "Review ready.", error=".seat-lock")
        self.assertFalse((self.writer / ".seat-lock").exists())
        self.assertFalse((self.review / "inbox/news.md").exists())
        lock.rmdir()
        remove = Path.rmdir
        def deny(path):
            if path == lock:
                raise PermissionError("lock busy")
            return remove(path)
        err, out = io.StringIO(), io.StringIO()
        with patch.object(Path, "rmdir", deny), redirect_stderr(err), redirect_stdout(out):
            rc = inbox_min.main(["send", str(self.writer), self.review.name, "news.md",
                                 "notice", "News", "--body", "Review ready."])
        self.assertEqual(rc, 3)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("operation applied", err.getvalue())
        self.assertTrue(lock.is_dir())
        self.assertFalse((self.writer / ".seat-lock").exists())
        self.assertEqual(inbox_min.find(self.review, "news.md")[1].body, "Review ready.")
    def test_interrupted_delivery_leaves_final_name_free(self):
        name = "delivery.md"
        program = """
import os, sys
from unittest.mock import patch
import inbox_min, seat_min
def stop(descriptor):
    os.ftruncate(descriptor, 13)
    os._exit(73)
with patch.object(seat_min.os, 'fsync', stop):
    sys.exit(inbox_min.main(sys.argv[1:]))
"""
        args = ["send", str(self.writer), self.review.name, name, "notice", "News", "--body", "Review ready."]
        result = subprocess.run([sys.executable, "-B", "-c", program, *args],
                                cwd=Path(inbox_min.__file__).parent, timeout=15)
        self.assertEqual(result.returncode, 73)
        target = self.review / "inbox" / name
        self.assertFalse(target.exists())
        part, = target.parent.glob(".delivery.md.*.part")
        self.assertEqual(part.stat().st_size, 13)
        self.invoke(*args, error=".seat-lock")
        part.unlink()
        for root in (self.writer, self.review):
            (root / ".seat-lock").rmdir()
        self.invoke(*args)
        self.assertEqual(inbox_min.find(self.review, name)[1].body, "Review ready.")

if __name__ == "__main__":
    unittest.main()
