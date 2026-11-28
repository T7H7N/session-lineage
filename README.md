<h1><picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner.svg">
  <img src="docs/assets/banner-light.svg" alt="session-lineage · Handoff between coding sessions">
</picture></h1>

Carry unfinished work from one session to the next with a file-based handoff.

[![License: MIT](https://img.shields.io/badge/license-MIT-32705E?style=flat)](LICENSE) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-32705E?style=flat) [![Tests on main](https://img.shields.io/github/actions/workflow/status/T7H7N/session-lineage/tests.yml?branch=main&label=tests&style=flat)](https://github.com/T7H7N/session-lineage/actions/workflows/tests.yml)

**[Get started](#reach-generation-2-in-your-repository)**　·　English · [한국어](README.ko.md)

### What it solves

<table>
<tr>
  <td width="33%" valign="top"><img src="docs/assets/feature-1.svg" width="30" alt=""><br><strong>Working note</strong><br>Keep the working note and pending requests with the project.</td>
  <td width="33%" valign="top"><img src="docs/assets/feature-2.svg" width="30" alt=""><br><strong>Committed baton</strong><br>Close the outgoing generation against a committed handoff.</td>
  <td width="33%" valign="top"><img src="docs/assets/feature-3.svg" width="30" alt=""><br><strong>Next owner</strong><br>Let the next owner check the baton and take the seat.</td>
</tr>
</table>

<picture>
  <source media="(max-width: 600px)" srcset="docs/assets/workflow-compact.svg">
  <img src="docs/assets/workflow.svg" alt="Outgoing session, committed handoff pack, and incoming session; open requests travel with the note.">
</picture>

<picture>
  <source media="(max-width: 600px)" srcset="docs/assets/usage-compact.svg">
  <img src="docs/assets/usage.svg" alt="Terminal session initializing a project and seating its first owner.">
</picture>

Use this file-based session handoff protocol when a project will pass between several coding sessions. A project folder (the **cockpit**) holds a working note, a journal for each owner's tenure (a **generation**) and an inbox. The **baton** in the outgoing journal gives the next action and its pass condition. A successor can answer a request that arrived before the handoff.

The Python commands run locally. The operator assigns the project and opens the next conversation. An owner alias such as `editor` is a label in a file. The operator confirms who is using it. No app integration or background service is required.

## Compatibility

- **Built with.** Written and used in Claude Code (the desktop app's Code tab and the CLI). The two test suites run in CI on Ubuntu and Windows with Python 3.10 through 3.13.
- **Independent of the agent tool.** `tools/seat_min.py`, `tools/inbox_min.py` and the replay scripts use only the Python standard library, and the handoff checks call Git. They work on plain files and read no hook event, session log or session ID from any agent tool. The protocol in `docs/` describes the operator's steps in general terms.
- **Left to you.** Starting or clearing a conversation, changing the model setting and reading a context meter depend on your app. This repository contains no hooks or adapters for Claude Code, Codex or any other agent tool.

## Reach generation 2 in your repository

**Five-minute start.** Copy the release contents into an empty writable folder and open a terminal there. In PowerShell or a POSIX shell, make sure `python` starts Python 3.10 or later. Step 1 needs only Python. Use fresh names for the project and handoff file.

1. Create the project folder and record its first owner.

   ```console
   python -B tools/seat_min.py init blog-migration
   python -B tools/seat_min.py seat blog-migration --expect 0 --owner editor
   ```

   Expect `Created blog-migration.` and `Seated generation 1.` Inspect the owner in `blog-migration/cockpit.md` and the new journal. You can stop here.

2. **Continue to the first handoff.** The operator needs Git on PATH, a working tree containing this folder, a configured commit author and permission to stage and commit. Set these up with your Git client. As the outgoing owner, open `blog-migration/cockpit.md`. Under `## Current work`, replace the placeholder and write “Verify the preview feed before switching the public address.” Append these lines to `blog-migration/lineage/generation-1.md`.

   ```markdown
   ## Baton
   Inspect both preview feed spellings. Pass if each reaches an Atom feed in at most one redirect.
   ```

3. In `blog-migration/lineage/index.md` change the generation 1 row from `In tenure` to `Closed`. Append the line `- Generation 1 closed.` under `## Succession log`. Stage and commit the entire project folder using your Git client. Then run:

   ```console
   python -B tools/seat_min.py close blog-migration
   python -B tools/seat_min.py pack blog-migration handoff.txt --handoff
   ```

   Close verifies the baton, closed row, matching log event and clean tracked files, then prints the pack's SHA-256. Pack publishes the completed file under an unused name outside the cockpit.

4. The operator opens a fresh conversation or clears the current one using the app's reset control. To change the model or reasoning setting for the next generation, do it now, after the reset and before seating ([why](docs/seating.md)). The incoming owner reads `handoff.txt` in full and checks the feed acceptance condition. If an addendum or request arrived, the outgoing owner commits the change, repeats close and builds a newly named pack. Read that file and pass its name to the seating command.

   ```console
   python -B tools/seat_min.py seat blog-migration --expect 1 --owner editor --pack handoff.txt
   ```

5. Expect `Seated generation 2.` Check the new row and `lineage/generation-2.md`. Repeat the last command to confirm that it rejects the old generation number, then commit the accepted state. The CLI checks the alias, generation and entire pack against the committed handoff. The operator confirms the context change and the successor confirms reading.

The expected number is the generation already on disk. For a new alias, see [nominating the successor](docs/seating.md). The suites exercise real files with simulated Git responses. A live Git checkout and an app reset require the operator steps above. If an operation stops, inspect the [exit status and recovery files](tools/TOOLS.md). Original files survive a handled seating error if the writer can restore the earlier files.

## Prior art and what differs

| Project | What we learned from its implementation | How session-lineage handles the problem |
|---|---|---|
| [Session Handoff Kit](https://github.com/bens27/session-handoff-kit) | Its checkpoint and restart flow checks ownership and duplicate takeovers before resuming. | The successor accepts a nominated seat at an expected generation after reading the resident note in full. |
| [Claude Sessions](https://github.com/hex/claude-sessions) | Its rotation record preserves lineage across a clear, and incoming files can wake a waiting session. | An operator starts the fresh context. The folder retains the baton, later addenda and open messages for that reader. |
| [Gas Town](https://github.com/gastownhall/gastown/blob/94cc82289d2ead275a62e1db4ef1d4ada4a1f98e/docs/concepts/identity.md) | Durable role identities keep work addressable as sessions turn over. | A seat's folder is its address. Each message records both seats and their generations at delivery. |
| [Gas City](https://github.com/gastownhall/gascity/blob/6dce31bbb68e31a95482815050a0ace951be47ce/engdocs/architecture/messaging.md) | Grouping related mail and identifying a message's immediate parent answer two different questions. | A reply cites one request filename. Closing it leaves sibling requests on the same subject open. |
| [agent-loom](https://github.com/osteele/agent-loom/blob/c19bc63f2da3e7c563118949893ec98367c9465f/README.md) | Its owner addressing and outstanding obligations make ambiguous recipients and pending answers explicit. | A sender can use a sibling folder directly. An owner alias must resolve to exactly one occupied seat. Each recipient files its own disposition. |
| [Overstory](https://github.com/jayminwest/overstory/releases) | Its release history describes a late completion from an earlier run being mistaken for completion of a newer one. | Our replay opens the follow-up before the old reply arrives and checks its bytes through both dispositions. |
| [agent-session-lineage](https://raw.githubusercontent.com/TardisBooo/agent-session-lineage/18ceca22f71596919a1c1e9b7b0864cc7fe381f4/README.md) | Its preview indexes existing session histories read-only and distinguishes recorded relationships from experimental native handoffs. | Here, accepting the seat writes the next journal and owner block. A separate read-only trace follows a reply to its request and both filing decisions. |
| [agent-mailbox](https://api.github.com/repos/mbackschat/agent-mailbox) | Its per-recipient index tracks a delivery by message ID across sessions. | A reply names the request file in the reviewing seat. The requester can inspect both filing decisions. |

The comparison covers the linked documentation and source revisions available during the review. It does not measure the projects in operation. The handoff and mailbox descriptions draw on the [restart checks](https://raw.githubusercontent.com/bens27/session-handoff-kit/2509edfa6a6140afa1f3c5a1010a7422c2e31044/skills/session-handoff/hooks/restart_preflight.py), [rotation guide](https://raw.githubusercontent.com/hex/claude-sessions/1bffb839754748f7201ff08678d6ad0549c2115c/skills/rotate/SKILL.md) and [delivery protocol](https://api.github.com/repos/mbackschat/agent-mailbox/contents/COMMUNICATION.md?ref=725c71806d2ba4dab8d062a1f8683eaa9868fb0f). The surveyed records did not establish a single completed request with generation-by-generation evidence of both parties changing hands. The [two-seat replay](examples/two-seat-roundtrip/REPRODUCE.md) supplies a fictional exchange readers can rebuild and inspect.

## What the tests prove

Run `python -B tools/test_seat_min.py -v` for the seating checks. The suite uses real temporary files and simulated responses from Git.

| Method | Property exercised |
|---|---|
| `test_two_generations` | The pack carries the entire note, baton through its addendum and open inbox. A nominated alias takes generation 2 once. |
| `test_write_failure_preserves_previous_generation` | Fail each journal, index and owner-note replacement in turn. If the writer can restore the earlier files, their bytes match the originals and a retry succeeds. |
| `test_duplicate_seating` | Repeating an accepted request fails on its stale generation and changes no files. |
| `test_occupied_seat` | With a ready baton, a clean cockpit and the correct generation, an unassigned alias is refused. |
| `test_close_without_baton` | An absent baton blocks close before repository inspection and leaves the files intact. |
| `test_missing_empty_quoted_and_duplicate_batons` | Fenced examples, empty bodies and duplicate headings cannot stand in for a baton. |
| `test_dirty_untracked_and_unverifiable` | Changed files, missing tracking or a failed repository lookup block close. |
| `test_no_overwrites` | Existing output, a pack inside the cockpit, an existing cockpit or an occupied lock stops the operation. A competing creator retains its empty directory. |
| `test_incomplete_recovery_retains_originals` | A second failure during rollback leaves the originals, the intermediate journal and a blocking lock. |
| `test_stale_pack_after_addendum` | An addendum invalidates the old pack. The CLI accepts the regenerated pack. |
| `test_closed_row_and_event_required` | Both close and seating check the journal link, closed row and exactly one matching event. |
| `test_lock_cleanup_reports_applied_state` | A retained lock after success and after refusal produces distinct exit statuses. |
| `test_interrupted_pack_never_claims_final_name` | A child process exits during staging. Only a temporary file contains the partial bytes. |
| `test_inbox_change_during_verification` | Editing an open request during the clean-tree check invalidates the handoff. |
| `test_visible_baton_and_line_endings` | A visible indented heading and a leading BOM work. Comments cannot supply a baton. CRLF records retain their line endings. |
| `test_reading_copy_and_handoff` | A generation with no current baton cannot issue a handoff. A later working copy identifies its predecessor. |

Run `python -B tools/test_inbox_min.py -v` for the inbox and round-trip checks.

| Behavior | Method | Property exercised |
|---|---|---|
| Handoff | `test_late_reply_traces_across_both_handoffs` | Both owners change. The trace connects the successors' reply and disposition to the predecessors' request, and the result reaches the working note. |
| Retry | `test_filename_reuse_preserves_state` | An occupied filename, open or filed, blocks delivery even with explicit duplicate permission. All files keep their bytes. |
| Follow-up | `test_followup_stays_open_through_redelivery` | The second request stays open and byte-identical from delivery through the late copy's disposition. |
| Routing | `test_self_delivery_refused` | Sending to oneself by folder or alias fails without writing. |
| Routing | `test_ambiguous_owner_refused` | Two occupied folders with the same owner alias cause refusal without delivery. |
| Duplicate | `test_renamed_body_can_only_be_read` | An identical reply under another name is refused. Explicit redelivery can be filed only as read. One applied reply remains. |
| Closure | `test_close_scope_is_one_named_request` | One request closes once while the next request for the same guide remains open. |
| Hold | `test_hold_and_rejection_keep_evidence` | A held request stays open with its release condition. Closing records the rejection and reason in the trace. |
| Citation | `test_citation_must_name_a_request_from_recipient` | An unknown filename, a path or a request from a different seat cannot serve as the reply's parent. |
| Replay | `test_published_roundtrip_replays_byte_for_byte` | Rebuilding in a new folder yields the exact published file set and contents, including both packs and the trace. |
| Body bytes | `test_body_file_identity_survives_hold_and_filing` | CRLF body bytes survive a hold and close. The duplicate check rejects those bytes and distinguishes an LF edit. |
| Recovery | `test_archive_move_failure_can_be_retried` | A failed archive move restores the open message byte for byte. Retrying files it successfully. |
| Recovery | `test_archive_recovery_retains_message` | A failed move and failed restore preserve the original message and the pending disposition for inspection. |
| Delivery | `test_delivery_cleanup_and_contention` | A busy recipient blocks delivery. A release failure after delivery reports the applied message and retained lock. |
| Delivery | `test_interrupted_delivery_leaves_final_name_free` | A child exits after writing 13 bytes. Both locks remain, and the final inbox name is still free. |

## Follow a request through two handoffs

From the `session-lineage` root run the command below with an unused destination name. It runs offline. The guide link review closes, the anchor review stays open, and a late copy receives a read disposition. See the [replay steps](examples/two-seat-roundtrip/REPRODUCE.md), [recorded trace](examples/two-seat-roundtrip/record/trace.txt) and [inbox protocol](docs/inbox.md).

```console
python -B examples/two-seat-roundtrip/replay.py review-run
```

## Continue with the example

[Replay the blog migration](examples/REPRODUCE.md) through generation 3. Compare the [incoming pack](examples/incoming-pack.txt) with the [closed request](examples/blog-migration/inbox/closed/feed-check.md). The operator still decides whether to switch the public address.

Before taking ownership, read the [protocol](docs/protocol.md), [seating](docs/seating.md) and [tenure](docs/tenure.md). Consult [closing](docs/closing.md), [folder limits](docs/folders.md), [lifecycle](docs/lifecycle.md) and [gauges](docs/gauges.md) when those decisions arise. See [command outcomes and recovery](tools/TOOLS.md) for exit codes and file checks. The CLI assumes one trusted local writer. The operator confirms the context change, sets thresholds and makes commits.

## Feedback

Tried it? Share what worked and what got in the way in [Discussions](https://github.com/T7H7N/session-lineage/discussions). Use [Issues](https://github.com/T7H7N/session-lineage/issues) for bugs.
