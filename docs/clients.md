# Connect SocialBu to AI clients

SocialBu uses one hosted Streamable HTTP MCP server:

```text
https://socialbu.com/mcp
```

There is no server to run and no API key to copy. A compatible client opens SocialBu in your browser so you can sign in and authorize the connection.

## Portable configuration

Use this shape in clients that accept the standard `mcpServers` configuration:

```json
{
  "mcpServers": {
    "socialbu": {
      "type": "streamable-http",
      "url": "https://socialbu.com/mcp"
    }
  }
}
```

Some clients use `http` as the name for Streamable HTTP:

```json
{
  "mcpServers": {
    "socialbu": {
      "type": "http",
      "url": "https://socialbu.com/mcp"
    }
  }
}
```

After saving the configuration, start the client's MCP sign-in or reconnect flow. Finish authorization on `socialbu.com`.

## Client instructions

### ChatGPT

Until SocialBu is available in the ChatGPT app directory, add it as a custom MCP app:

1. Open **Settings → Security and login** and enable developer mode.
2. Open **ChatGPT Plugins**, select the plus button, and create a plugin with MCP.
3. Enter `SocialBu` and `https://socialbu.com/mcp`.
4. Complete the SocialBu authorization flow.

The exact menu labels can vary by ChatGPT plan and workspace policy. Workspace administrators may need to allow custom apps.

### Codex

Install this repository as an Agent Plugin when it is listed in the plugin directory. For a direct connection, use the Codex CLI:

```bash
codex mcp add socialbu --url https://socialbu.com/mcp --oauth-resource https://socialbu.com/mcp
codex mcp login socialbu
```

The included [`skills/socialbu`](../skills/socialbu) instructions teach Codex how to select tools and handle publishing and destructive actions safely.

### Cursor

Add the remote server in Cursor settings, or save the following as `.cursor/mcp.json` in a project:

```json
{
  "mcpServers": {
    "socialbu": {
      "url": "https://socialbu.com/mcp"
    }
  }
}
```

Cursor supports Streamable HTTP with OAuth. Use **Settings → Tools & MCP** to authenticate or inspect the connection. The Cursor Marketplace manifest is `.cursor-plugin/plugin.json`. It lists the skills and points `mcpServers` at `mcp.json`, which is `https://socialbu.com/mcp`. The root `plugin.json` remains the portable Agent Plugin manifest.

### Claude Code

Install the SocialBu plugin marketplace and plugin:

```text
/plugin marketplace add socialbu/socialbu-agent
/plugin install socialbu@socialbu-agent
```

For MCP-only installation:

```bash
claude mcp add --transport http socialbu https://socialbu.com/mcp
```

Run `/mcp` in Claude Code to complete OAuth authorization or inspect connection status.

### Claude.ai and Claude Desktop

1. Open [SocialBu in the Claude directory](https://claude.ai/directory/socialbu) and add the connector.
2. Sign in to SocialBu and authorize the connection.
3. Enable SocialBu in your conversation and ask Claude to list your connected accounts.

Your workspace administrator may need to enable the connector. For manual setup, add `https://socialbu.com/mcp` as a custom connector in Claude’s Connectors settings. See the [SocialBu Claude setup guide](https://socialbu.com/integrations/claude).

### Gemini CLI

Install the complete extension from GitHub:

```bash
gemini extensions install https://github.com/socialbu/socialbu-agent
```

Restart Gemini CLI after installation. It reads `gemini-extension.json` and discovers the bundled SocialBu skill automatically.

### GitHub Copilot

Install the complete Agent Plugin in Copilot CLI:

```bash
copilot plugin marketplace add socialbu/socialbu-agent
copilot plugin install socialbu@socialbu-agent
```

For an MCP-only connection:

```bash
copilot mcp add --transport http socialbu https://socialbu.com/mcp
```

In VS Code, create `.vscode/mcp.json`:

```json
{
  "servers": {
    "socialbu": {
      "type": "http",
      "url": "https://socialbu.com/mcp"
    }
  }
}
```

Open that file and select **Start** or **Auth** above the server entry to complete OAuth. GitHub Copilot's cloud coding agent and cloud code review do not currently support OAuth-protected remote MCP servers, so use SocialBu from Copilot CLI or IDE agent mode instead.

### Windsurf

Open **Windsurf Settings → Cascade → MCP Servers**, add a remote HTTP server named `socialbu`, and use `https://socialbu.com/mcp`. Connect only if the installed Windsurf version offers OAuth for remote MCP servers. Do not substitute a copied access token.

### Cline and Roo Code

Remote OAuth support varies by version. If the MCP Servers panel offers remote Streamable HTTP with OAuth, add `https://socialbu.com/mcp` as `socialbu` and complete browser authorization. If it accepts only a local command or pasted credentials, this SocialBu connection is not supported safely by that version.

### Zed

Add SocialBu as a remote MCP server from the Agent Panel settings. Use `https://socialbu.com/mcp` as the URL and authenticate through the browser when prompted.

### OpenCode

Add the remote server:

```bash
opencode mcp add socialbu --url https://socialbu.com/mcp
```

Run `opencode mcp auth socialbu` to authorize the connection.

### Grok Build

Install SocialBu from the Grok plugin marketplace when its listing is available. The repository also contains [Grok plugin metadata](../.grok-plugin/plugin.json) for direct or organization-managed installation.

### Qwen Code

Qwen Code loads this repository as a portable Agent Plugin:

```bash
qwen extensions install socialbu/socialbu-agent
```

### OpenClaw

Install the bundle with the scheduler and calendar skills and the SocialBu OAuth MCP configuration:

```bash
openclaw plugins install clawhub:@socialbu/socialbu-agent
```

Start a new session and use **Settings → MCP → SocialBu → Sign in** to authorize your account in the browser. The bundle declares OAuth explicitly; keep authentication in OpenClaw's credential storage.

For a direct MCP connection, use the configuration below.

Open **Settings → MCP**, add a server named `socialbu`, choose **Streamable HTTP**, and enter `https://socialbu.com/mcp`. Set `auth` to `oauth` in the scoped configuration editor. The corresponding server configuration is:

```json
{
  "mcp": {
    "servers": {
      "socialbu": {
        "url": "https://socialbu.com/mcp",
        "transport": "streamable-http",
        "auth": "oauth"
      }
    }
  }
}
```

Select **Sign in** for SocialBu and authorize your account in the browser. Verify the connection with `openclaw mcp doctor socialbu --probe` before asking the agent to use SocialBu.

The reusable [`skills/socialbu`](../skills/socialbu) folder can be installed as a skill alongside that connection. See [OpenClaw's MCP guide](https://docs.openclaw.ai/tools/mcp) for installation-specific sign-in and Gateway requirements.

### Other MCP clients

Use the portable `mcpServers` configuration at the top of this page. The client must support all three of these features:

- MCP Streamable HTTP
- OAuth authorization-server discovery
- Dynamic client registration or another standards-compatible OAuth client flow

DeepSeek is a model provider rather than one install target. Any DeepSeek-powered agent client with those MCP features can connect to the same endpoint.

## Troubleshooting

- **The client asks for an API key:** choose the OAuth or remote HTTP connection type. SocialBu does not require a pasted key.
- **Authorization restarts or reports an invalid target:** remove the old connection and add it again using the exact URL shown for your client above.
- **Tools are missing:** reconnect, then check your SocialBu plan, team role, and connected accounts. The server returns only the tools and data available to the signed-in user.
- **A client supports only local stdio servers:** use a maintained MCP remote-to-stdio bridge that supports OAuth, or use the [SocialBu CLI](https://github.com/socialbu/socialbu-cli). Do not place session tokens in configuration files.

For product setup help, see the [SocialBu MCP page](https://socialbu.com/mcp-server). Packaging issues belong in this repository's [issue tracker](https://github.com/socialbu/socialbu-agent/issues).

Client interfaces change frequently. The setup above follows the current official documentation for [OpenAI plugins](https://developers.openai.com/plugins/deploy/connect-chatgpt), [Cursor MCP](https://docs.cursor.com/context/model-context-protocol), [Claude MCP](https://docs.claude.com/en/docs/mcp), [Gemini CLI extensions](https://geminicli.com/docs/extensions/reference/), [GitHub Copilot MCP](https://docs.github.com/en/copilot/how-tos/provide-context/use-mcp-in-your-ide/extend-copilot-chat-with-mcp), [Zed MCP](https://zed.dev/docs/ai/mcp), and [OpenCode MCP](https://opencode.ai/v2/docs/mcp-servers).
