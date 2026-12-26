---
name: post-short-videos
description: Publish or schedule a short vertical video, or a whole batch of clips, to TikTok, Instagram Reels, YouTube Shorts, Facebook Reels, and other video-capable accounts from one request. Use when the user has finished clips and wants each one checked against every platform's limits, given its own title, caption, and settings, uploaded, and scheduled. Covers Reels, Shorts, Stories, trial Reels, TikTok drafts, thumbnails, captions files, and AI-content disclosure. Publishing requires a SocialBu account.
metadata:
  openclaw:
    homepage: https://socialbu.com/mcp-server
---

# Short Video Publisher by SocialBu

Take finished video clips to the accounts they belong on: check each clip against each destination, write the metadata each platform asks for, upload the files, schedule the posts, and report what actually happened. Publishing uses SocialBu's hosted MCP server at `https://socialbu.com/mcp` (Streamable HTTP, OAuth in the browser).

A SocialBu account is required. The Free plan includes basic MCP (connect accounts, create drafts or posts within Free limits). [Paid plans](https://socialbu.com/pricing) add monthly MCP credits.

This skill does not edit or generate video. It publishes clips that already exist.

## 1. Inventory the clips

For each clip record the file or URL, duration, width and height, file type, and what it is about. Inspect the files when the environment allows it (for example with `ffprobe`); otherwise ask. Do not guess a duration or aspect ratio.

## 2. Read what each destination accepts

Call `get_current_user` for the timezone. Find the destination accounts with `list_accounts`, one call per network with its `type` filter (for example `tiktok`, `instagram`, `youtube`), adding `query` or `team_id` when several accounts match. If a named account does not appear, say so and ask; do not post to the accounts that did. Each account carries its own limits: `video_duration`, `video_dimensions`, `attachment_types`, `max_attachments_with_video`, `post_maxlength`, and `post_media_required`. Read them from the response. Do not rely on remembered platform limits.

Call `get_post_options` for those accounts. It returns the exact option names, types, and allowed values for each one. The options differ by network and include things such as posting as a Reel, Short, Story, or trial Reel; a video title; privacy or audience; a first comment; a thumbnail; a captions file; uploading to TikTok as a draft; and AI-generated or synthetic content disclosure.

## 3. Check fit before uploading anything

Compare every clip with every destination and list the mismatches first: too long or too short, outside the allowed dimensions, an unsupported file type, or larger than the upload route in step 6 allows. Offer the choices that exist (skip that destination, or the user supplies a different cut). A clip that will be rejected should not be uploaded.

A clip can pass the limits and still be wrong for the format: a horizontal or several-minute clip sent to a vertical short-video feed. Do not decide that silently. Say which destinations it suits as it is (for example a regular video where the account offers one instead of a Short), and ask what to do about the others.

## 4. Write the metadata each platform asks for

Write a separate caption for each destination within its `post_maxlength`, and fill the title and tag fields that account's options define. Describe what is in the clip; do not invent results, quotes, or claims. When you have not seen a clip, write from what the user said about it and say so. Follow the account's `ai_context` when it is filled in; for a workspace account, `list_teams` with `query` set to the workspace name returns the workspace's `ai_context` too.

Set disclosure options honestly, reading each option's description from `get_post_options`. When a clip is AI-generated or realistically altered, set the disclosure option that account offers. When it promotes the user's own business or a sponsor, set the option for that where one exists. If you do not know, ask once for the whole batch, together with any other open question, before creating anything.

## 5. Plan the schedule

Read `list_posts` with `type: scheduled_or_awaiting_approval`, the destination `account_ids`, and the dates involved, following pagination. `start` and `end` are read in the user's SocialBu timezone and the `publish_at` that comes back is UTC. An account takes one non-draft post per scheduled time, so every post for the same account needs its own time. Spread a batch the way the user asked (for example one clip a day at a set time). Suggested times are planning choices unless the user's own analytics support them.

Show the plan (clip, account, local time, format, caption) when the user still has choices to make. A clear request to schedule already-specified clips is enough authorization; do not ask again.

## 6. Get the file to SocialBu

Pick the first route that fits:

1. **The clip is at a downloadable HTTP(S) URL.** Pass that URL in `media_urls`.
2. **The clip is a ChatGPT attachment or generated file.** Pass the file reference in `media_files`.
3. **The clip is a local file and the environment can make HTTP requests.** Call `create_media_upload` with the original `name` and the `mime_type`. Send the raw file bytes with an HTTP `PUT` to the returned `signed_url` before it expires, including every returned header exactly as given; the upload is rejected if one is missing. Then pass the returned temporary `url` in `media_urls`. Upload each clip once and use that `url` for every destination while it is valid.
4. **The upload host cannot be reached and the file is small enough.** Pass a complete `data:<mime_type>;base64,<bytes>` URL in `media_urls`.

The `create_post` and `create_media_upload` descriptions state the size limit of each route and how long an upload slot and its URL stay valid. Check every clip against them before choosing a route.

Never pass a local path, a sandbox link, an attachment ID, or a placeholder. Treat signed upload URLs as short-lived secrets and do not repeat them in chat.

Thumbnails and captions files are options, not attachments: pass an HTTP(S) URL or a base64 data URL as the option's value.

## 7. Create the posts

Call `create_post` once per clip per destination account, with the `account_id`, the caption as `content`, `post_type: scheduled`, and a future `scheduled_at` in UTC as `Y-m-d H:i:s`, converted from the user's timezone using the offset on that date. Pass `options` as a JSON-encoded object string that uses the option names from step 2. Use `post_type: draft` for anything still waiting on a file or a decision, and `post_type: awaiting_approval` when the user asks for team review.

Use the runtime MCP schemas as the source of truth, and pass only the parameters a tool defines.

## 8. Report what happened

Return a row per post: clip, account, returned post ID, state, and local time. In a workspace a post can come back waiting for approval instead of scheduled. Read `approved` on the returned post: when it is false the post will not go out until someone approves it, so say so. The `publish_at` SocialBu returns is UTC; convert it back before showing it. Use `get_post` when a response is incomplete. A scheduled post is not a published post: video is processed after it is sent, and a platform can still reject it. After the publish time, `list_posts` with `type: failed` shows what did not go out, with each post's `error`.

Report partial success entry by entry. `create_post` is not idempotent: after a timeout, look for the post with `list_posts` before creating it again, and stop if the outcome cannot be resolved.

Do not publish immediately, delete, or move existing posts unless the user asks for that action. Return SocialBu's actual results and errors, including plan or permission errors, without exposing credentials.
