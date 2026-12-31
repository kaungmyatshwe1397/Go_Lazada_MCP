# Lazada MCP

A local proof of concept for searching Lazada Thailand, comparing prices and adding an approved item to your cart. Inspired by [@ericzakariasson's Uber Eats MCP Server](https://github.com/ericzakariasson/uber-eats-mcp-server).

- Playwright scripts handle the browser steps, so the server needs no separate AI model or API key.
- Checkout stays manual so you can review the item, shipping and total before paying.

## What is MCP?

The [Model Context Protocol](https://modelcontextprotocol.io/docs/getting-started/intro) is an open standard that lets AI clients discover and use tools. This server provides five Lazada shopping tools.

---

## Setup

### 1. Clone the project

Replace `<repository-url>` with the project's Git clone URL.

```sh
git clone <repository-url> Go_Lazada_MCP
cd Go_Lazada_MCP
```

### 2. Install Python dependencies with uv

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then create the project environment and install the locked dependencies.

```sh
uv sync
```

### 3. Install Playwright and Chromium with Node.js

Install [Node.js LTS](https://nodejs.org/) with npm. Run these commands on a computer where Chromium can open a browser window.

```sh
npm install --no-save playwright
npx playwright install chromium
```

**Sign in to Lazada before using your cart**

```sh
node browser.cjs login
```

Sign in manually in the Chromium window, then close the tab before asking your agent to use Lazada.

> [!NOTE]
> Playwright uses a separate browser profile, so it won't inherit your usual browser's login. Keep `.lazada-profile/` private and repeat the command if your session expires. You can try a public search without signing in.

### 4. Choose a client

Run your client's setup command from the project root or paste the prompt below into your coding agent.

#### PROMPT

> Configure Lazada MCP for your client using the matching setup command in README.md. Preserve my existing settings and verify that all five tools are available without changing my cart.

| Client | MCP settings | Setup command |
| :--- | :--- | :--- |
| <img src="https://www.google.com/s2/favicons?domain=cursor.com&sz=64" width="20" alt=""> **Cursor** · Recommended | [`mcp.json`](clients/cursor/mcp.json) | `uv run setup_client.py cursor` |
| <img src="https://www.google.com/s2/favicons?domain=claude.ai&sz=64" width="20" alt=""> **Claude Code** | [`.mcp.json`](clients/claude-code/.mcp.json) | `uv run setup_client.py claude` |
| <img src="https://www.google.com/s2/favicons?domain=gemini.google.com&sz=64" width="20" alt=""> **Gemini CLI** | [`settings.json`](clients/gemini/settings.json) | `uv run setup_client.py gemini` |
| <img src="https://www.google.com/s2/favicons?domain=openai.com&sz=64" width="20" alt=""> **OpenAI Codex** | [`config.toml`](clients/codex/config.toml) | `uv run setup_client.py codex` |
| <img src="https://www.google.com/s2/favicons?domain=antigravity.google&sz=64" width="20" alt=""> **Google Antigravity** | [`mcp_config.json`](clients/antigravity/mcp_config.json) | `uv run setup_client.py antigravity` |

Restart your client and approve `lazada-mcp` if prompted. The installer keeps other settings and stops if it finds a conflicting Lazada entry.

---

## Try asking

> Search Lazada Thailand for a Logitech M170 wireless mouse. Compare prices and show the three cheapest listings with product links. Leave my cart unchanged.

The first tool call opens Chromium. Later calls reuse the same tab. You can take over to select options and complete checkout yourself. Pause agent requests while checking out because another call can navigate away from the page.

Closing the window ends the browser session. The next request opens a new window with your saved profile. Stopping the MCP server also closes Chromium. Close the window before running the separate login command.

If you later add an item and receive no confirmation, check your cart before retrying.

---

[Architecture limitations and trade-offs](architecture-limitations-and-trade-offs.md)

---

<details>
<summary>Can I use Python for Playwright?</summary>

Yes. This version runs `browser.cjs` with Node.js. A Python-only version would need to port those actions to [Playwright for Python](https://playwright.dev/python/) and update `server.py`.

</details>

<details>
<summary>Debugging with MCP Inspector</summary>

Use [MCP Inspector](https://github.com/modelcontextprotocol/inspector) to check tools independently of your agent.

```sh
npx @modelcontextprotocol/inspector@latest
```

Select stdio, set the command to `uv` and enter `run python server.py` as the arguments.

</details>
