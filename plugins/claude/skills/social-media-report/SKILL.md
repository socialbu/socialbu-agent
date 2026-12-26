---
name: social-media-report
description: Build a weekly or monthly social media performance report from real account data, with follower and reach changes, engagement trend, best and weakest posts, what to repeat, and next steps. Use for client reports, team updates, or a performance review across X, LinkedIn, Instagram, Facebook, TikTok, YouTube, Pinterest, Threads, and more. Pulls the numbers through SocialBu analytics; can also work from an export or numbers the user supplies.
metadata:
  openclaw:
    homepage: https://socialbu.com/mcp-server
---

# Social Media Report by SocialBu

Produce a report a client or a team can read in two minutes: what changed, what worked, and what to do next, with every statement tied to a number. Pulling the data uses SocialBu's hosted MCP server at `https://socialbu.com/mcp` (Streamable HTTP, OAuth in the browser) and requires a SocialBu account with the accounts connected. Without a connection, build the same report from an export or figures the user provides, and say that is the source.

## 1. Fix the scope

Settle the period, the accounts, and the reader before pulling anything. Use what the user said. "Last week" means the last complete Monday to Sunday in the user's timezone unless they say otherwise; "last month" means the last complete calendar month. With no period given, use the last seven complete days. Compare against the period of equal length just before it, and put both date ranges at the top of the report so the reader can correct them. Call `get_current_user` for the timezone.

## 2. Pull the data without flooding the context

Several of these tools return very large results when asked for everything. Ask narrowly, and pass only the parameters a tool defines; the runtime MCP schemas are the source of truth.

**Accounts.** Find them with `list_accounts`, using its `type` filter for the network (for example `instagram` or `linkedin`) together with `query` for the name or `team_id` for the workspace. You need each account's `id`, `name`, and `type`. When a named account does not appear, say so in the report; do not quietly report on the ones that did.

**Followers.** Call `get_account_metrics` with `account_ids`, `date_from`, `date_to` (`YYYY-MM-DD`, both required), and `metrics` as one comma-separated string of exact names. Start with `followers,followers_count,fans,subscribers`: the name differs by network, and a name an account does not have is left out of its result. Never pass `*`, alone or inside a name. It matches every breakdown a network keeps, such as followers by country or by industry, and the result becomes too large to read.

Read the result correctly:

- each daily `value` is the change from the day before, not a total
- adding a period's daily values gives the net change in followers for that period
- `latest` holds the most recent total and the time it was read. Show that date with the figure: it is not the figure at the end of the period, and it can be a few days old

**Engagement.** Use `get_post_metrics`, once per account so each account gets its own row. It covers the posts published inside the period and gives likes, comments, and shares by the day they were recorded, so two periods of equal length compare fairly. A day or a measure that is absent from the result was not returned; it is not zero. `get_engagement_trend` returns a different overall series that will not match these figures, so do not mix the two in one report.

**Best posts.** `get_top_posts` with `date_from`, `date_to`, and a small `limit`, for the report period only. It ranks all the accounts you pass together, so larger networks crowd out smaller ones: call it per account when each account needs its own best post. Each post carries its own reach or impressions. A post's `engagement_rate` is not on the same scale on every network, so do not quote or compare rates; use the counts.

**How much was posted, and what failed.** `list_posts` uses `start` and `end`, not `date_from` and `date_to`. A date without a time means midnight, so end the range at `23:59:59` on the last day. To count, pass `limit: 1` and read `total`. Use `type: published` for output and `type: failed`, for the report period, for what did not go out; each failed post carries its `error`.

**Reach, impressions, and views.** Read these with a second `get_account_metrics` call that names them and sets `calculate_growth: false`, so each day shows the figure SocialBu stored for it. Names differ by network; a name the account does not have is left out, and that cell is then not available. The same goes when the tool does not define `calculate_growth`. Then look at the values before adding anything, because networks store these two ways:

- values that rise day after day toward the `latest` figure are a running total. The period's figure is the last day minus the first
- values that move up and down on their own are one figure per day. The period's figure is their sum, labelled as daily figures added together, since one person can be counted on several days

Pull followers, engagement, reach, and the post count for the comparison period too.

The scorecard counts what was recorded inside the period. A post's own numbers are totals to date, so the best-posts table will not add up to the scorecard; say so once in the data notes. Stories count as published posts: when a period includes them, give the split.

If SocialBu returns a plan or permission error, report it as returned and point to [pricing](https://socialbu.com/pricing). Do not fill the gap with estimates.

## 3. Read the numbers honestly

- A metric a network does not return is missing, not zero. Say which metrics are missing for which account.
- Do not add up measures that mean different things on different networks without labeling them.
- With small numbers, give the counts. "Comments went from 4 to 7" is clearer than "up 75%".
- Describe what happened together, not what caused what, unless the data shows it. Posting more video in a week where reach rose is an observation.
- Judge a post against other posts on the same account, not against another network.
- The numbers on a single post keep growing after it goes out, so an older post has had longer to collect them. Say so when comparing a recent post with an older one.
- An empty result for a period means no data was returned for it. Check the account and dates before calling it a bad week.

## 4. Write the report

Lead with the finished report, not with setup notes.

**Summary.** Three lines at most: the biggest change, the best thing that happened, and the one thing to do next.

**Scorecard.** One row per account:

| Account | Followers (change) | Posts published | Engagement (change) | Reach or impressions (change) |
| --- | --- | --- | --- | --- |

Mark a cell as not available when the network did not return it, or when it could not be totalled.

**What worked.** The top posts, each with its numbers and what is observably different about it: format, topic, day, or time.

**What did not.** Failed posts with the error SocialBu returned. Name weak posts only when you read every post of the period for that account (`list_posts` with `limit: 5`, following `nextPage`); otherwise leave them out and say so in the data notes.

**Next steps.** Up to three, each tied to a number above and specific enough to act on this week.

**Data notes.** Period, timezone, accounts covered, the comparison period, and anything missing or unverified.

Match the reader, and write for the user's own team when no reader is named. A client report leaves out tool names and internal detail. A team report can name the posts to repeat and the accounts that need reconnecting. Provide a document, slides, or CSV when the user asks for one and the client can create files.

## 5. Offer the follow-through

When the user wants to act on a recommendation, plan the posts with the `social-media-calendar` skill or draft them through SocialBu. Reporting does not authorize creating, changing, or deleting posts.

Return real numbers from real tool results. Never invent a metric, a post, or a trend, and do not expose credentials or account data unrelated to the request.
