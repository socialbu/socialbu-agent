---
name: daily-social-brief
description: Produce a short daily social media brief covering what publishes today, what failed or is stuck, accounts that need reconnecting, posts waiting for approval, conversations waiting for a reply, and yesterday's standout post. Use for a morning check-in, a scheduled or recurring agent run, or when the user asks what is going on with their social accounts. Read-only; requires a SocialBu account.
metadata:
  openclaw:
    homepage: https://socialbu.com/mcp-server
---

# Daily Social Brief by SocialBu

Answer one question in under a minute of reading: does anything on the user's social accounts need them today? Uses SocialBu's hosted MCP server at `https://socialbu.com/mcp` (Streamable HTTP, OAuth in the browser).

A SocialBu account is required. The Free plan includes basic MCP (connect accounts, create drafts or posts within Free limits). [Paid plans](https://socialbu.com/pricing) add monthly MCP credits. A section that depends on a feature the plan does not include, or that the user has not switched on, is replaced by one line saying so.

This skill only reads. It does not retry, reschedule, reply, approve, or reconnect anything. Offer those as next steps and act only when the user asks.

## Gather

Use the runtime MCP schemas as the source of truth, and pass only the parameters a tool defines. Ask for small pages: a post or a conversation is a large record, so use `limit: 10` (posts) or `per_page: 10` (conversations) and follow `nextPage`, or pass `limit: 1` and read `total` when only a count is needed.

1. `get_current_user` for the timezone. Work out today's and yesterday's dates in that timezone. `list_posts` reads `start` and `end` in the user's SocialBu timezone; the `publish_at` it returns is UTC, so convert it before showing a time.
2. `list_accounts` once. It gives the name behind every `account_id` that posts and conversations carry, the workspace each account belongs to (`team_id` and `team.name`), and which accounts have `active: false`. An inactive account does not publish until the user reconnects it.
3. Decide the scope. Use the workspace the user named. When they named none and the accounts span several workspaces, cover posts for all of them, and say in the brief which workspaces the inbox check covered.
4. `list_posts` with `type: scheduled` for today. `start` and `end` are inclusive and a date without a time means midnight, so give full timestamps from the start to the end of today.
5. `list_posts` with `type: failed` for the last three days. Each post carries its `error`.
6. `list_posts` with `type: awaiting_approval`, once with today's `start` and `end` for the posts that are due today, and once with `limit: 1` and no dates for how many are waiting in total.
7. `list_inboxes` with the `team_id` of each workspace in scope (`0` is Personal). An inbox that is not `active` is not collecting anything: report that instead of saying nobody is waiting. For each active inbox, call `list_inbox_conversations` with its `id` as `inbox_id` and `unread_only: true`. Unread is the test, not `status: open`: a closed conversation can still hold an unread message. Reading does not mark anything read.
8. `get_top_posts` with `date_from` and `date_to` both set to yesterday and `limit: 3`. When it comes back empty, check `list_posts` with `type: published` for yesterday so the brief can tell "nothing was published" from "no numbers yet".

If a call returns a plan or permission error, leave that section out and note it once. If a result is too large to read, narrow it with `team_id`, `account_ids`, or a smaller page, and say what the brief did not cover.

## Write the brief

Keep it short enough to read on a phone, with the same three headings every day so changes stand out. Name accounts by their name and network, never by ID. Put what needs a person first.

**Needs you**
- failed posts, each with its account, what it was, and the error SocialBu returned
- scheduled posts whose time has already passed without publishing, when you know the current time
- accounts that need reconnecting
- posts waiting for approval that are due today, each on one line, then one count for the rest
- unread conversations, leads and complaints first
- when none of these apply, one line saying nothing needs them today

**Going out today**
- each scheduled post with its local time, account, and the first words of the copy
- a day with nothing scheduled, stated plainly

**Yesterday**
- the standout post, its numbers, and the measure that makes it the standout, or one line saying nothing was published or no numbers came back

Use local times in the user's timezone. Give counts and names; do not pad the brief with advice.

## Recurring runs

For a scheduled run, compare against the previous brief when the client keeps one, and lead with what changed. Do not send or post the brief anywhere the user did not set up.

## Next steps to offer, not take

- fix and reschedule a failed post
- reconnect an account (`get_account_connection_url` with the account's ID returns the link for the user to open)
- approve or reject waiting posts
- work through the inbox with the `social-inbox-triage` skill

Return real results from real tool calls. Never invent a post, a count, or a metric, and do not expose credentials or account data unrelated to the request.
