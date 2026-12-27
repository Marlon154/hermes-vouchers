# 0011: The agent asks before saving

Date: 2026-12-27 · Status: Accepted

## Situation

An agent that reads a photo can misunderstand a date or a condition. It can also be misled by text in a photo or message.

## Decision

- `voucher_add` saves only with `confirmed: true`. Without it, the tool checks the data and returns a preview for the user.
- Codes come from the decoder. With no or several results, the tool tells the agent to ask.
- There is no tool to delete items. The agent can mark them as used or archived, which the user can undo.
- PINs need an explicit parameter.

## Consequences

- Adding by chat takes two steps.
- The confirmation is a safeguard against mistakes, not a security barrier: an agent could set `confirmed` without asking.
  The damage is limited, because nothing can be deleted.

## Rejected

- **Saving at once and correcting later.** A wrong expiry date is noticed when the voucher has expired.
- **A delete tool with confirmation.** Archiving is enough in a chat.
