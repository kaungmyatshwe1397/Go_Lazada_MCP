const path = require("node:path");
const fs = require("node:fs");

function playwright() {
  try { return require("playwright"); }
  catch {
    const cli = path.join(process.env.APPDATA || "", "npm/node_modules/@playwright/cli/node_modules/playwright");
    if (fs.existsSync(cli)) return require(cli);
    throw Error("Install Playwright as described in README.md.");
  }
}

function extract(cards) {
  const rows = new Map();
  for (const card of cards) {
    const link = card.querySelector('a[href*="/products/"]');
    if (!link) continue;
    const url = new URL(link.href);
    const title = link.title || link.innerText || card.querySelector("img")?.alt;
    const price = card.innerText.match(/฿\s*([\d,]+(?:\.\d+)?)/);
    if (url.origin !== "https://www.lazada.co.th" || !title || !price) continue;
    rows.set(url.pathname, {title: title.trim(), price_thb: Number(price[1].replaceAll(",", "")), url: url.href});
  }
  return [...rows.values()].slice(0, 40);
}

async function run({action, query, url}) {
  const context = await playwright().chromium.launchPersistentContext(
    path.join(__dirname, ".lazada-profile"), {headless: false, locale: "en-US"});
  try {
    const page = context.pages()[0] || await context.newPage();
    page.setDefaultTimeout(15000);
    if (action === "login") {
      await page.goto("https://www.lazada.co.th/", {waitUntil: "domcontentloaded"});
      console.error("Sign in manually, then close the tab.");
      await page.waitForEvent("close", {timeout: 0});
      return {closed: true};
    }
    const target = action === "search" ? "https://www.lazada.co.th/catalog/?q=" + encodeURIComponent(query)
      : action === "cart" ? "https://cart.lazada.co.th/cart" : url;
    await page.goto(target, {waitUntil: "domcontentloaded", timeout: 30000});
    if (action === "search") {
      const cards = page.locator('[data-qa-locator="product-item"], [data-tracking="product-card"]');
      await cards.first().waitFor({timeout: 60000});
      const rows = await cards.evaluateAll(extract);
      if (!rows.length) throw Error("No priced listings readable. Check the search page.");
      return rows;
    }
    if (action === "cart") {
      const items = page.locator(".cart-item, .cart-item-inner");
      await items.first().waitFor({timeout: 90000});
      return [...new Set(await items.allInnerTexts())];
    }
    const title = await page.locator("h1").first().innerText();
    const price = await page.locator(".pdp-v2-product-price-content-salePrice, .pdp-price_type_normal, .pdp-product-price").first().innerText();
    if (action === "details") return {title, price, url: page.url()};
    if (action !== "add" || new URL(page.url()).origin !== "https://www.lazada.co.th"
        || new URL(page.url()).pathname !== new URL(url).pathname) throw Error("Unexpected product page.");
    const button = page.getByRole("button", {name: /^(add to cart|เพิ่มลงรถเข็น|ใส่รถเข็น)$/i});
    await button.click();
    const confirmation = page.getByText(/added to (your )?(shopping )?cart|เพิ่มสินค้าในรถเข็นเรียบร้อยแล้ว/i);
    const confirmed = await confirmation.first().waitFor({timeout: 12000}).then(() => true, () => false);
    return {title, price, confirmed, message: confirmed ? "Lazada displayed an add confirmation."
      : "Unconfirmed. Check the cart before retrying. Login or variant selection may be required."};
  } finally { await context.close(); }
}

module.exports = {extract};
if (require.main === module) {
  run(process.argv[2] === "login" ? {action:"login"} : JSON.parse(fs.readFileSync(0, "utf8"))).then(data => process.stdout.write(JSON.stringify(data)))
    .catch(err => { console.error(err.message.split("\n")[0], "Check browser access, login, page layout or empty results."); process.exitCode = 1; });
}
