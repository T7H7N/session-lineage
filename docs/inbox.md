# Use the seat inbox

Send to a seat when its current owner or successor owes a decision. Each occupied seat has a stable folder under the same parent. A filename identifies one delivery within that receiving seat and remains reserved after filing. Use lowercase letters, digits and hyphens for folder names and message stems, beginning with a letter. Give messages the suffix `.md`.

| Title marker | What the recipient owes |
|---|---|
| `[request]` | Carry out the named action and record the result. |
| `[check]` | Inspect a condition and record the observation and decision. |
| `[reply]` | Match the result to the cited request and decide what to do with it. |
| `[notice]` | Read the information and record any effect on the seat's work. |

`send` builds the title from the kind and subject. The envelope records each folder and generation at delivery. The body follows a blank line. **The first body line of a reply is the complete original request or check filename**, followed by the result on the next line. The cited file must belong to the reviewing seat's open or closed inbox and have come from the reply recipient. Keep folder and file names stable so later readers can follow the citation.

Run these commands from the release root with two occupied sibling seats. Give the sender's path and the recipient's folder name. An address such as `@reviewer` must identify exactly one current owner among those siblings. Self-delivery is refused.

```console
python -B tools/inbox_min.py send docs-site link-audit guide-links.md request "Review the guide link" --body "Check the destination of the guide link before publication."
python -B tools/inbox_min.py hold link-audit guide-links.md --reason "Result awaits review" --until "Successor checks the recorded destination" --by link-audit
```

A hold leaves the file in the open inbox. Its `Hold` line records the reason, observable release condition and responsible party. Revisit it when the condition is met. A new hold replaces the current condition. Filing preserves the last hold as history.

Prepare a UTF-8 file named `answer.txt` with the following two lines. Body-file input preserves its line endings and final newline.

```text
guide-links.md
The guide link resolves to the installation page.
```

```console
python -B tools/inbox_min.py send link-audit docs-site guide-result.md reply "Guide destination" --body-file answer.txt
python -B tools/inbox_min.py close link-audit guide-links.md applied "Returned the observation in guide-result.md."
python -B tools/inbox_min.py trace docs-site guide-result.md
```

The receiving writer verifies the observation, records the guide destination in the working note, then files the answer.

```console
python -B tools/inbox_min.py close docs-site guide-result.md applied "Recorded the guide destination in the working note."
```

| Disposition | When to file |
|---|---|
| `applied` | Record the completed work or change and its evidence. |
| `read` | Reading satisfies the obligation. Requests and checks qualify only as identified redeliveries. |
| `rejected` | Record why the work was declined. Notify the sender or record why a reply was impossible. |

`close` records the recipient's generation and reason and moves exactly one file to `inbox/closed/`. Its sibling requests stay open. A review round is complete when the reviewer has answered and filed the cited request and the requester has checked and filed the answer. The pair of dispositions is the completion record. The tool maintains no additional work ledger. If the move fails, inspect the exit status. A successful restore leaves the open item ready for retry. Exit 5 preserves the original and the pending disposition under the [recovery procedure](../tools/TOOLS.md).

## Redelivery

A repeated filename always fails. For a new filename, `send` compares SHA-256 digests of the exact UTF-8 bodies of structured messages in that recipient's open and closed inbox. A changed title or hold leaves the body digest unchanged. The default is to warn and refuse. With `--allow-duplicate` the new file records the earlier filename and accepts only a `read` disposition. Edits to the body, including line endings, yield a different digest. The reviewer checks whether differently worded messages report the same work.

`trace` reads one reply and follows its first body line to the cited file in the sending seat. It prints both filenames, delivery generations, dispositions or open status, and any hold or redelivery evidence. Hand-written notes without the structured envelope still travel in seat packs. Use the [two-seat replay](../examples/two-seat-roundtrip/REPRODUCE.md) to see the full exchange.
