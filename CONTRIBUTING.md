# Contributing

Describe the handoff or inbox rule your change affects. Use fictional seat names, observations and paths in examples. For a behavior change, include the smallest regression case that shows which files should change and which should keep their bytes.

Run both suites from the repository root. When an example changes, rebuild its record and inspect the changed files before proposing the update.

```console
python -B tools/test_seat_min.py -v
python -B tools/test_inbox_min.py -v
```
