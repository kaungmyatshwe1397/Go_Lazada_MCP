"""Lazada Thailand shopping tools over MCP stdio."""
import atexit
import json
import subprocess
from pathlib import Path
from threading import Lock, Timer
from urllib.parse import urlsplit

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

server = MCPServer("lazada-mcp")
lock = Lock()
worker = None


@atexit.register
def close_browser():
    global worker
    proc, worker = worker, None
    if proc is None:
        return
    try:
        proc.stdin.close()
    except OSError:
        pass
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
    proc.stdout.close()


def browser(action, **args):
    global worker
    with lock:
        try:
            if worker is None or worker.poll() is not None:
                close_browser()
                worker = subprocess.Popen(
                    ["node", str(Path(__file__).with_name("browser.cjs")), "--session"],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8",
                )
            timer = Timer(150, worker.kill)
            timer.start()
            try:
                worker.stdin.write(json.dumps(dict(action=action, **args)) + "\n")
                worker.stdin.flush()
                reply = json.loads(worker.stdout.readline())
            finally:
                timer.cancel()
        except FileNotFoundError:
            raise ToolError("Install Node.js and Playwright. See README.md.")
        except (OSError, ValueError):
            close_browser()
            raise ToolError("Browser disconnected or timed out. Check your cart before retrying.")
        if "error" in reply:
            raise ToolError(reply["error"])
        return reply["result"]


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
    try:
        server.run()
    finally:
        close_browser()
