# Respond to monitoring alerts

Use this guide if the conversation app reports context usage or a project has a separate monitor.

| Observation | Response |
|---|---|
| Context usage reaches a configured threshold | Apply the highest matching [tenure rule](tenure.md). Treat a missing reading as an unknown usage level. Check the app's meter or use the next work boundary for a manual decision. |
| Unresolved inbox items accumulate | Count open requests, checks, replies and notices separately. Review the oldest unresolved check and its hold condition. |
| The working note is hard to read or the journal is stale | Check the [folder budget](folders.md) and compare the current work with its latest recorded result. |
| An acknowledgment is due | Reread the changed rule. Acknowledge only the version actually read. |
| Output contains repeated or damaged text | Compare recent output with the source. If output quality is declining, record the evidence and prepare a handoff. |
| A hold condition clears or an assignment goes quiet | Read the original request. The recipient files the message. The sender checks the answer and outstanding follow-up before marking the assignment complete. |

A working hook with no active warning can be quiet. Check its registration and last successful reading before interpreting silence. The CLI supplies no usage meter.
