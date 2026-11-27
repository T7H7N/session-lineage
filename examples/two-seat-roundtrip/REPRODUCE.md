# Replay a review after both seats change hands

From the parent of the checkout, run the following commands. Choose a destination that does not exist. Python 3.10 or later is sufficient.

```console
cd session-lineage
python -B examples/two-seat-roundtrip/replay.py review-run
python -B tools/inbox_min.py trace review-run/docs-site guide-result.md
python -B tools/inbox_min.py trace review-run/docs-site late-copy.md
```

The [replay](replay.py) runs the two command-line parsers, writes actual files and sets a fictional clock. At each commit point it snapshots the seat's bytes and supplies the clean/changed and tracked-file responses to the seating command. It models both context changes in one process. A second run needs a fresh destination. After interruption, keep the partial run for inspection and start the replay in another unused directory. For an interrupted CLI operation, follow the [recovery steps](../../tools/TOOLS.md).

| Order | Actions performed by the replay | What to inspect |
|---|---|---|
| 1 | Run `init` and `seat --expect 0` for both folders. The writer sends `guide-links.md` to the reviewer, who holds it pending a check of the observed destination. | The outgoing [reviewer's pack](record/link-audit-handoff.txt) includes the open request, its hold and the recorded observation. |
| 2 | Each owner writes a baton, nominates the successor and closes the journal's index row. For each seat run `close`, build the pack with `--handoff`, read it and pass that file to `seat --expect 1 --pack`. | The [writer's index](record/docs-site/lineage/index.md) and [reviewer's index](record/link-audit/lineage/index.md) name both generations. |
| 3 | The new writer sends `guide-anchors.md` about the same guide. The new reviewer reads the old observation, sends `guide-result.md` with `guide-links.md` on its first body line, then files the answered request as applied. | The [original request](record/link-audit/inbox/closed/guide-links.md) identifies the two seats at generation 1. The [follow-up](record/link-audit/inbox/guide-anchors.md) was delivered at generation 2. |
| 4 | The new writer follows the citation, checks the result, updates the working note and closes the reply as applied. | The [filed answer](record/docs-site/inbox/closed/guide-result.md) and [working note](record/docs-site/cockpit.md) show who used the observation and where it went. |
| 5 | Send the same reply body under `late-copy.md` with `--allow-duplicate`. The writer files it as read. Trace both replies. | The [late copy](record/docs-site/inbox/closed/late-copy.md) names its predecessor. The [trace](record/trace.txt) leads back to the same request both times. The anchor check remains open. |

Run `python -B tools/test_inbox_min.py -v` from the release root to compare every rebuilt file with the shipped record, verify the unchanged follow-up at each step, and exercise refusal paths. The [inbox guide](../../docs/inbox.md) gives the individual send, hold, trace and close commands.
