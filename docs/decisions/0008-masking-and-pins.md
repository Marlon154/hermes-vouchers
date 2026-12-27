# 0008: Masking and PINs

Date: 2026-12-27 · Status: Accepted

## Situation

Anyone with the code, and sometimes the PIN, can spend a voucher. Lists are seen over the shoulder, and chat messages stay
on many devices.

## Decision

- Lists and reminders show `····` and the last four characters, and only `····` for codes shorter than eight.
- Only the detail view of one item contains the full code.
- PINs are never part of an item. They have their own request on the page and their own parameter for the agent.

## Consequences

- Four characters are enough to tell two cards apart.
- The masking happens in `core/store.py`, so no caller can forget it.
- It is no protection against someone who is logged in. They can open every item.

## Rejected

- **Encrypting codes and PINs in the database.** The key would have to be on the same server, because reminders and the
  agent need the data without a person present.
