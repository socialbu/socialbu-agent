<p align="center">
  <img src="assets/logo.svg" alt="SocialBu" width="236">
</p>

# SocialBu for AI agents

The official SocialBu plugin and remote MCP integration. It lets supported AI clients work with the SocialBu accounts, posts, queues, analytics, automations, curated content, media, and social listening data that you authorize.

The hosted MCP server is the source of truth. This repository contains portable agent instructions and client manifests, with no proxy server, duplicated business logic, API keys, or local runtime.

## Connect

Use this remote MCP server with Streamable HTTP and OAuth:

```text
https://socialbu.com/mcp
```

Your client opens SocialBu in a browser. Sign in and approve the connection there. Do not paste a SocialBu password or API token into a prompt.

## Install

### Agent skill

Install the reusable SocialBu skill in clients supported by the Agent Skills installer:

```bash
npx skills add socialbu/socialbu-agent
```

Choose the skill for the task:

- [Social Media Scheduler by SocialBu](skills/socialbu): schedule, publish, reply to, and delete posts, manage connected accounts and queues, and review results through SocialBu.
- [Social Media Content Calendar by SocialBu](skills/social-media-calendar): turn a brief into a calendar with platform-specific drafts. Planning works without an account; saving or scheduling posts uses SocialBu.
- [Content Repurposing by SocialBu](skills/social-content-repurposing): turn one article, video, podcast, or update into separate posts written for each network. Writing works without an account; saving or scheduling posts uses SocialBu.
- [Short Video Publisher by SocialBu](skills/post-short-videos): check finished clips against each account's limits, write the titles and captions, upload them, and schedule them to TikTok, Reels, Shorts, and other video-capable accounts.
- [Social Media Report by SocialBu](skills/social-media-report): build a weekly or monthly performance report from real account data, with what worked and what to do next.
- [Social Inbox Triage by SocialBu](skills/social-inbox-triage): sort comments, direct messages, and reviews, flag leads and complaints, draft replies, and send the ones you approve.
- [Daily Social Brief by SocialBu](skills/daily-social-brief): a short read-only summary of what publishes today, what failed, and what is waiting for a reply or approval.

Connect the MCP URL as well when using SocialBu tools if the client does not install bundled MCP servers from `mcp.json`. A SocialBu account is required for those tools. The Free plan includes basic MCP (connect accounts, create drafts or posts within Free limits). [Paid plans](https://socialbu.com/pricing) add monthly MCP credits.

### OpenClaw

Install the Social Media Manager bundle, which includes the skills and the SocialBu OAuth MCP connection:

```bash
openclaw plugins install clawhub:@socialbu/socialbu-agent
```

Start a new session, then open **Settings → MCP** and select **Sign in** for SocialBu. Authorize your account in the browser.

### Gemini CLI

```bash
gemini extensions install https://github.com/socialbu/socialbu-agent
```

Restart Gemini CLI after installation, then authorize SocialBu when prompted.

### Claude web and desktop

Open [SocialBu in the Claude directory](https://claude.ai/directory/socialbu), add the connector, and sign in to SocialBu to authorize access. See the [Claude setup guide](https://socialbu.com/integrations/claude) for the connection steps.

### Claude Code

```text
/plugin marketplace add socialbu/socialbu-agent
/plugin install socialbu@socialbu-agent
```

The Claude plugin connects to `https://socialbu.com/mcp`.

### GitHub Copilot CLI

```bash
copilot plugin marketplace add socialbu/socialbu-agent
copilot plugin install socialbu@socialbu-agent
```

### Qwen Code

```bash
qwen extensions install socialbu/socialbu-agent
```

### Other clients

See [client setup instructions](docs/clients.md) for ChatGPT, Codex, Cursor, GitHub Copilot, Windsurf, Cline, Zed, OpenCode, Grok Build, Qwen Code, and direct MCP configuration.

## What agents can do

On the accounts you connect, the hosted server can:

- Inspect connected accounts, teams, posts, queues, analytics, and listening results
- Create drafts, schedule posts, update posts, and request publication
- Send inbox replies, direct messages, and comments where the network allows it
- Delete posts, queue items, comments (where the network allows), listening data, and a connected account
- Hide or restore comments, and archive or restore saved Listen items
- Work with custom publishing queues, media uploads, and automations (new automations start off)
- Create a workspace, move an account you own into it, and assign an inbox conversation to a teammate who already has inbox access

No tool takes a payment or changes a subscription or a teammate's role. Some lookups and video briefs spend plan credits. Connecting an account only returns a link you finish in the browser. The server cannot invite or remove team members.

Available operations depend on the user's plan, permissions, teams, connected networks, and account types.

## Existing SocialBu CLI

The separate [SocialBu CLI](https://github.com/socialbu/socialbu-cli) remains available for terminal scripts and environments that do not support MCP. This plugin does not bundle or duplicate it.

## Support

- [MCP setup page](https://socialbu.com/mcp-server)
- [SocialBu help center](https://help.socialbu.com/)
- [Report a packaging problem](https://github.com/socialbu/socialbu-agent/issues)
- [Security policy](SECURITY.md)
