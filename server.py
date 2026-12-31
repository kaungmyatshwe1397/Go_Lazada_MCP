"""Lazada Thailand shopping tools over MCP stdio."""
import json
import subprocess
from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

server = MCPServer("lazada-mcp")
lock = Lock()


def browser(action, **args):
    with lock:
        try:
            proc = subprocess.run(
                ["node", str(Path(__file__).with_name("browser.cjs"))],
                input=json.dumps(dict(action=action, **args)), capture_output=True,
                encoding="utf-8", timeout=150,
            )
        except FileNotFoundError:
            raise ToolError("Install Node.js and Playwright. See README.md.")
        except subprocess.TimeoutExpired:
            raise ToolError("Browser timed out. Check your cart before retrying.")
    if proc.returncode:
        raise ToolError(proc.stderr.strip()[:500] or "Browser failed to start.")
    return json.loads(proc.stdout)


def product_url(url):
    parts = urlsplit(url)
    if (parts.scheme != "https" or parts.netloc != "www.lazada.co.th"
            or not parts.path.startswith("/products/") or "\\" in url
            or ".." in parts.path or not parts.path.endswith(".html")):
        raise ToolError("Use a full https://www.lazada.co.th/products/...html link.")
    return url


def listings(query):
    if not query.strip():
        raise ToolError("Enter a product name.")
    return browser("search", query=query.strip())


@server.tool()
def search_products(query: str) -> list[dict]:
    """Return up to ten Lazada Thailand listings with product URLs and THB prices."""
    return listings(query)[:10]


@server.tool()
def compare_prices(query: str) -> list[dict]:
    """Rank up to 40 first-page listings by advertised THB price, excluding shipping."""
    rows = listings(query)
    return sorted(rows, key=lambda row: row["price_thb"])[:10]


@server.tool()
def get_product_details(url: str) -> dict:
    """Read the current title and displayed price from a Lazada Thailand product link."""
    return browser("details", url=product_url(url))


@server.tool()
def add_to_cart(url: str, quantity: int = 1) -> dict:
    """Add one default selection after explicit user approval. Never checks out."""
    if quantity != 1:
        raise ToolError("This demo supports one unit per call.")
    return browser("add", url=product_url(url))


@server.tool()
def view_cart() -> list[str]:
    """Read visible item rows in the dedicated Lazada browser profile."""
    return browser("cart")


if __name__ == "__main__":
    server.run()
