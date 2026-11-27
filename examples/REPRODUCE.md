# Replay the blog migration

From the parent of the checkout, enter the release as shown below. Choose an existing empty folder under a Git repository you control and pass its path to the script. Python 3.10 or later and a Git executable are required. Each prompt names the folder to commit using your usual Git client. Stage its new files as well as changes. Press Enter after the commit succeeds.

```console
cd session-lineage
python -B examples/replay_blog.py path/to/empty-folder
```

The [replay script](replay_blog.py) calls the regular CLI argument parser in the order below. It sets a fictional April 2032 clock for repeatable journal dates. It supplies fictional preview responses and a context reading so you can replay the owner's decisions offline. The two repository checks use your working tree. The replay simulates session changes in a single process.

| Stage | CLI arguments in the destination folder | Inputs and manual steps |
|---|---|---|
| Open the subject | `init blog-migration`, then `seat blog-migration --expect 0 --owner editor` | Record twelve matched article paths, an open feed request, the journal baton and its trailing-slash addendum. Mark the index row closed and commit the cockpit at the prompt. |
| Verify and accept generation 2 | `close blog-migration`, `pack blog-migration article-handoff.txt --handoff`, then `seat blog-migration --expect 1 --owner editor --pack article-handoff.txt` | The pack contains the complete note, addendum and open request. The editor prepares two verification rows, holds the request until evidence arrives and receives the fictional responses. |
| Close generation 2 | `close blog-migration` | When the work unit ends, simulated context usage is 57% against the example's 55% threshold. The editor records where the evidence is, leaves the request open and commits at the second prompt before the check. |
| Accept generation 3 | `pack blog-migration incoming-pack.txt --handoff`, then `seat blog-migration --expect 2 --owner editor --pack incoming-pack.txt` | The editor reads both response rows in the open request, applies its acceptance condition and moves the file to the closed inbox with the disposition. |
| Inspect the result | `pack blog-migration seat-pack.txt` | The working note now records that the operator still needs to approve the switch. This in-tenure reading copy identifies generation 2 as the baton source and reports an empty inbox. |

Compare the [incoming pack](incoming-pack.txt), [closed request](blog-migration/inbox/closed/feed-check.md), [three journal links](blog-migration/lineage/index.md) and [resulting pack](seat-pack.txt). Commit the final generation if you want to keep the result. For your own project use the regular CLI, which records today's date.
