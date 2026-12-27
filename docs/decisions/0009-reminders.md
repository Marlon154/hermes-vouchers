# 0009: Reminders

Date: 2026-12-27 · Status: Accepted

## Situation

Reminders should come 30 and 7 days before expiry, once each, by WhatsApp, in German, and not at all when there is nothing
to say.

## Decision

- One Hermes cron job without a language model runs `hermes vouchers daily`. Its output is the message, and no output
  means no message.
- An item is due when it has *at most* 30 or 7 days left and was not yet reminded at that step for this expiry date.
- Everything due goes into one message. If an item passes both steps at once, it reminds once.
- A reminder is marked as sent after it was printed.
- Gift cards without balance do not remind.
- The language is a plugin setting, with Hermes' display language as default.
- `hermes vouchers setup` creates the job. Target, time and time zone are parameters.

## Consequences

- Missed days are made up for. A new expiry date starts again.
- If Hermes accepts the text but the messenger does not deliver it, the reminder is not repeated. `hermes cron list`
  shows failed deliveries.
- The job costs nothing and cannot invent anything.

## Rejected

- **Exactly 30 and 7 days.** If the server is off that day, the reminder is lost.
- **Creating the job during installation.** The plugin does not know where to send, and should not message anyone unasked.
- **An agent that writes the message.** It costs money, may fail, and would see all vouchers every day.
