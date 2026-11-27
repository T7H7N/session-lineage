# Close a generation

At a work boundary, the outgoing owner prepares a handoff that a fresh conversation can verify.

1. Review the working note against the journal and update stale entries. Save operator input that belongs in the project records. If a source is unavailable, record what is missing and how to check it. Move completed history intact and repair its links.
2. If the completed task changed what remains to do, update the working note. Verify changed assets and what is currently installed. For session-bound jobs, give the output location, restart instructions and person responsible.
3. Append a section headed `## Baton` to the current journal. State each open obligation, its next action, location and pass condition. The CLI accepts zero to three spaces before the heading, a leading UTF-8 BOM and trailing horizontal whitespace. Include at least one visible line of prose before the next level-one or level-two heading. Put examples in Markdown fences. HTML comments and fenced examples cannot supply the heading or its required body.
4. In `lineage/index.md`, change the current journal's row to `Closed`. Under `## Succession log`, add one event, for example `- Generation 1 closed.`. A dated event can begin `- 2032-04-08. Generation 1 closed.`. Check that no row remains in tenure. If another alias will take over, record the [nomination](seating.md). Commit the entire cockpit with your Git client.
5. Run `close`, then `pack` with an unused output name and `--handoff`. Record the filename and the pack SHA-256 printed by close. Until the incoming session accepts ownership, keep this revision available.
6. If a request arrives or a correction is needed, preserve the closed journal and append any correction below its baton. Commit all changes, repeat close, build a newly named pack and ask the successor to read that file in full before seating. A later commit to any of the handoff inputs can invalidate an earlier pack.

The operator opens a fresh conversation or uses the app's reset control. Confirm delivery before starting any timers or session-bound work. See [recovery after interruption](../tools/TOOLS.md) if publication or seating stops.
