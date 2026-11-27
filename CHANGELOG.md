# Changelog

## Unreleased

The seating guide now says when to change the model or reasoning setting: after the reset and before seating.

Successor seating now requires the exact handoff file via `--pack` and verifies the closed index row and its event. Rebuild and read the pack after an addendum. Interrupted publication keeps partial files under staging names. The [command guide](tools/TOOLS.md) describes recovery records and exit codes for retained locks.

## 0.2.0

Two seats can exchange requests and trace a successor's reply to its original request. The inbox supports holds, three filing dispositions and body-based redelivery checks. The [round trip](examples/two-seat-roundtrip/REPRODUCE.md) includes both handoffs and an open follow-up.

## 0.1.0

One seat can pass its complete working note, baton and open inbox to the next generation. The [seating tool](tools/seat_min.py) checks ownership, expected generation and the committed handoff files.
