# Keep the cockpit readable

Review the working note when it gets too large to read in one pass. Give the project a stable folder, a working note with a current owner, a journal per generation, a lineage index and an inbox with a closed archive. Keep the current table and event log together in `lineage/index.md` for the CLI.

| What to inspect | How to check it | What to change |
|---|---|---|
| The working note exceeds its reading budget | Choose a starting budget, for example 40 KiB of UTF-8 text (one KiB is 1,024 bytes). Try a complete read with the actual reader and verify the last line. | Move completed history to a linked note. Adjust the budget to the largest file the reader handles reliably. |
| The working note is difficult to scan | Compare line counts before and after moving finished work. Look for unrelated decisions packed into one line. | Split distinct rules at their boundaries. Preserve each condition and exception. |
| A reader returns only part of a file | Read numbered line ranges and check that they cover the entire file. | Record the last line read before requesting the next range. |

Move one passage first. Check the size reduction and confirm that active rules survived. Preserve earlier journals and identify factual corrections. When registering a manual tool, record its owner, purpose and path. For scheduled jobs, add the trigger, output and shutdown procedure.

The CLI includes all open inbox files. A separate manual reading list can include rule sections, older journals and conditional references. Always read the full working note, baton and open requests and checks. In other reference folders, include the five newest items if you need a starting limit. Record omitted items and raise the limit when an unresolved decision refers to an older one.
