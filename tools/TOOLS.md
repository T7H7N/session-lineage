# What the CLI does

The [seating commands](seat_min.py) and [inbox commands](inbox_min.py) operate on UTF-8 files. Run them on a local filesystem that supports exclusive directory creation and atomic publication in the destination directory. POSIX publication of a new file requires hard links. Use one cooperating writer at a time for each seat. On Windows, a file move can retry briefly if an access or sharing error leaves the source in place. A new pack still requires an unused final name.

| Command | What it checks or writes |
|---|---|
| `init` | Claims a new directory exclusively. Writes the index and blank inbox before publishing the vacant owner note. If setup stops, inspect the named folder and use a new destination for a fresh start. |
| `close` | Checks for a visible baton in the current journal, one closed index row pointing to that journal, one corresponding close event, clean repository status and tracking of every required file. Prints the SHA-256 of the complete expected pack. |
| `pack` | Writes and flushes a temporary file beside the output before publishing it under an unused name. Relative output paths start in the terminal's working directory. Add `--handoff` to require a closed generation. During a later tenure with no new baton, plain `pack` produces a labeled reading copy using the predecessor's baton. |
| `seat` | Checks the expected generation and nominated alias. A relative `--pack` path starts in the cockpit's parent directory. For a successor, the command repeats close verification and compares every byte of the supplied pack. The embedded checkpoint digest covers the working note, index, current journal and open inbox files, including their names. The writer publishes the journal and index before changing the owner. |
| `send`, `hold`, inbox `close` | Acquire the same seat lock. Delivery locks both seats in path order and publishes a complete new file. A hold replaces one open record. Filing records the disposition before moving the item into the archive. |

A pack preserves the note, journal excerpt and message bytes, including their line endings. UTF-8 journals may begin with a BOM. New files use LF. Inserted lines use the existing note or index's line endings when that file is consistently LF or CRLF. The example records are checked out with LF.

## Exit status and recovery

| Code | State | Operator action |
|---|---|---|
| 0 | Operation finished and all acquired locks were released. | Inspect the reported record. Commit changes you intend to keep. |
| 2 | Invalid command syntax. | Correct the arguments shown in the usage message. |
| 1 | Input refused or a file operation failed. | Read the diagnostic. An ordinary seating write failure preserves the earlier state if the CLI can restore the earlier files. Inspect the named destination if initialization stopped. |
| 5 | Recovery incomplete. The lock holds the original bytes and identifies the interrupted change. | Keep the lock while comparing and restoring the records as described below. |
| 3 | The operation was applied or verified. Cleanup failed. | Inspect the result and the path named in the diagnostic. Release a leftover lock only after checking the records. Repeating an applied operation can duplicate work. |
| 4 | The operation was refused and cleanup of an acquired lock also failed. | Resolve the reported refusal and check the named lock before retrying. |

After an abrupt stop, establish that no writer still owns the folder. Save a copy of the intermediate files and the contents of `.seat-lock`. For seating, compare `cockpit.md`, `lineage/index.md` and the new journal with the last commit, `cockpit.before`, `index.before` and `journal-name` in the lock. If the next owner, row and journal all agree, keep the accepted generation. To restore a failed seat, copy both originals back and remove only the newly created journal identified by the saved name after verifying its contents. For an interrupted inbox close, compare the open and filed paths with `message-name` and `message.before`. Preserve a completed filing, or restore the original open message and verify that it is the only copy. Compare the restored files byte for byte before clearing the lock and retrying. If evidence is missing, reconcile it with the last commit first.

For an interrupted delivery, inspect the target inbox, its closed archive and any sibling staging file named `.<message>.*.part`. Compare the final message with the intended delivery before retrying. After confirming the writer has stopped, remove its abandoned staging file and check both seat locks. A replay interrupted between commands may already have completed earlier deliveries.

For a pack, inspect both the requested output and any sibling matching `.<output>.*.part`. A process can stop before publication or after publishing a complete file. Discard abandoned staging files only after checking that the writer stopped. If the final name exists, compare its SHA-256 with the successful close output for the same committed revision. Keep the verified file or build a new pack under an unused name. Remove the verified stale lock before running another CLI command. These steps cover process interruptions. Filesystem or power loss may require restoring a backup.
