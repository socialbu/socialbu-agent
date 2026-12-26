![SocialBu](assets/logo.png)

# SocialBu

Plan, schedule, publish and reply on your connected social media accounts from Claude, using SocialBu.

The plugin connects Claude to SocialBu's hosted MCP server at `https://socialbu.com/mcp` and adds these skills:

- **Social Media Scheduler:** work with your connected accounts, drafts, scheduled posts, publishing queues, inbox, automations, social listening and analytics.
- **Social Media Content Calendar:** turn a brief or existing content into a dated calendar with drafts for each network. Planning works without an account.
- **Content Repurposing:** turn one article, video, podcast or update into separate posts written for each network. Writing works without an account.
- **Short Video Publisher:** check finished clips against each account's limits, write titles and captions, upload them and schedule them to TikTok, Reels, Shorts and other video-capable accounts.
- **Social Media Report:** build a weekly or monthly performance report from your account data.
- **Social Inbox Triage:** sort comments, direct messages and reviews, draft replies, and send only the ones you approve.
- **Daily Social Brief:** a read-only summary of what publishes today, what failed, and what is waiting for a reply or approval.

## What this plugin can do

The SocialBu server can take real actions on the social accounts you connect. In plain words:

**Publish and schedule posts.** It can create and schedule a post, edit a draft or scheduled post, and request that a scheduled or draft post be published now (`create_post`, `update_post`, `publish_post_now`). Publishing is requested asynchronously and may still need team approval; a successful request does not by itself mean the post is live. It can schedule an accepted workspace content suggestion (`accept_workspace_suggestion`). It can create a publishing queue, add content to it, and edit or reorder queue items (`create_queue`, `add_post_to_queue`, `edit_queue_post`, `reorder_queue_posts`). It can change a queue's name, schedule, destination accounts and on/off state, which controls what that queue posts automatically (`update_queue`). If you have the team approval permission, it can approve or reject posts waiting for approval (`review_post`, `bulk_review_posts`, `approve_post`, `reject_post`). Approval does not publish the post by itself.

**Send replies and messages.** From your social inbox it can send replies, direct messages and comments, and react to items, on the networks that allow it (`perform_inbox_action`, `reply_inbox_conversation`). A reply can stay queued until the network accepts it. It can also create an automation, which starts disabled, and turn automations on or off (`create_automation`, `toggle_automation`). Once enabled, an automation can act on its own when its trigger fires, such as a new message, comment, mention or RSS item.

**Delete and hide.** It can delete posts and queue items (`delete_post`, `delete_queue_post`). It can hide, unhide or delete comments on your accounts where the network allows it (`perform_inbox_action`, `hide_inbox_item`, `unhide_inbox_item`, `delete_inbox_item`). Deleting a comment can also remove its replies. It can remove a connected social account from SocialBu (`delete_account`). It can permanently delete a listening stream and the items saved in it (`delete_listen_stream`, `delete_listen_items`, `delete_listen_item`, `bulk_delete_listen_items`).

**Payments.** None. No tool charges a card, buys anything, or changes your SocialBu subscription. Some features spend credits already included in your plan, such as a curated video brief or a fresh public-profile lookup.

**Change access.** It can create a workspace and, if you ask, move an account you own into that workspace (`create_workspace`). It can assign a team inbox conversation to a teammate who already has inbox access (`perform_inbox_action` with assign, `assign_inbox_conversation`). It can remove a connected account (`delete_account`). It cannot invite or remove team members, and it cannot change their roles or permissions. To connect or reconnect an account, it only returns a SocialBu link that you open and finish yourself.

**Other changes.** It can update account settings such as display name, link shortening and AI writing instructions (`update_account`). It can update a workspace's business details, branding and AI writing instructions (`update_team_context`). It can change an inbox conversation's status or mark it read. It can reject a workspace content suggestion. It can create and update listening streams and archive their items. It can upload media, request text post suggestions, and create a curated video brief. It can report a missing capability to SocialBu (`get_more_tools`).

**Read-only.** Listing accounts, teams, posts, queues, inbox conversations, analytics, curated content, public profiles and examples of video openings does not change your accounts or content. A fresh public-profile or public-post lookup can spend a plan credit.

## Safety

- **OAuth sign-in.** You authorize the connection in your browser on SocialBu. Claude never sees your SocialBu password. Keep passwords and tokens out of chat.
- **Your own accounts only.** Tools act only on the social accounts and workspaces your SocialBu login can access. Your SocialBu plan, team permissions and approval rules still apply.
- **Review before anything goes out.** Ask Claude to save posts as drafts and review them in SocialBu before publishing, sending, deleting or changing access. Your Claude permission settings control which tools can run.
- **Check results.** Scheduled or queued means not yet published. A queued reply is not yet delivered. Check the post or inbox item status before retrying.
- **What is shared.** Requests send the relevant content and account identifiers to SocialBu's hosted service.

## Connect your account

Authorize SocialBu in your browser when Claude prompts you. Planning a calendar works without an account. Saving drafts, scheduling, publishing, replying and reading account data require a SocialBu account. See [SocialBu pricing](https://socialbu.com/pricing) for trial and plan options.

## Try it

- "Turn this campaign brief into a two-week content calendar."
- "Show my connected accounts and posts scheduled for next week."
- "Save these approved captions as drafts for my selected account."
- "Find unanswered comments on last week's posts and suggest replies. Don't send anything yet."
- "Turn this blog post into separate posts for LinkedIn, X and Instagram, and save them as drafts."
- "Schedule these five clips to TikTok, Instagram Reels and YouTube Shorts, one a day at 6 pm."
- "Build last week's performance report for my connected accounts."

[Setup guide](https://socialbu.com/mcp-server) · [Support](https://socialbu.com/contact) · [Privacy policy](https://socialbu.com/about/privacy) · [Terms](https://socialbu.com/about/terms)
