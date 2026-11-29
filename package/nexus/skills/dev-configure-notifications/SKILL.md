---
name: dev-configure-notifications
description: Set up Telegram, Discord, or Slack webhooks for engineering layer alerts — long-running task completion, build failures, security audit alerts.
---

# Dev Configure Notifications

Derived from oh-my-claudecode (MIT, Yeachan Heo). Adapted for the EvoNexus Engineering Layer.

Configure outbound notifications for engineering layer events: long-running task completion, build failures, critical security findings, etc.

## Use When
- You want to be notified when `dev-autopilot` finishes (it can take minutes)
- You want CI / build failure alerts in Telegram or Discord
- You want a sequential `delegate_task` call to the `vault-security` profile to ping you on CRITICAL findings, verifying the result before the next step. For large, multi-session, or parallel-independent alert runs, use a Kanban task instead: `kanban_create(title=..., assignee=<profile-slug>, body=...)`, `kanban_link(parent_id, child_id)`, `kanban_complete(task_id=..., summary=...)`, and `kanban_block(reason=<exact reason>)` on failure

## Channels Supported
- **Telegram** — via the existing EvoNexus `int-telegram` integration
- **Discord** — via webhook URL
- **Slack** — via webhook URL

## Workflow

### Step 1 — Pick the trigger
Common triggers:
- `dev-autopilot` completion
- Sequential `delegate_task` to `vault-security` — CRITICAL finding
- Sequential `delegate_task` to `oath-verifier` — FAIL verdict
- Sequential `delegate_task` to `hawk-debugger` — 3-failure circuit breaker

### Step 2 — Pick the channel
- Telegram (uses existing bot via `int-telegram`)
- Discord (needs webhook URL)
- Slack (needs webhook URL)

### Step 3 — Configure
Save webhook config to `~/.hermes/config.yaml` or env vars:

```json
{
  "engineeringLayer": {
    "notifications": {
      "telegram": {
        "enabled": true,
        "chatId": "${USER_TELEGRAM_CHAT_ID}",
        "triggers": ["autopilot.complete", "vault.critical", "oath.fail"]
      },
      "discord": {
        "enabled": false
      }
    }
  }
}
```

### Step 4 — Test
Send a test notification via the configured channel. Verify it arrives.

### Step 5 — Document
Save config notes to `workspace/development/research/[C]notifications-config-{date}.md`.

## Output Format

Notification message format:
```
🤖 [EvoNexus Eng] {agent} {event}
{summary}

📁 {path to artifact}
```

## Pairs With
- `int-telegram` (for Telegram delivery)
- `dev-autopilot` (most common notification source)
- `vault-security` profile via sequential `delegate_task` — CRITICAL finding alerts
- `update-config` (built-in skill for settings edits)
