# Architecture limitations and trade-offs

We chose Playwright because our shopping workflow follows predictable steps. It avoids extra model calls, but we maintain the code that finds prices and buttons on Lazada's pages.

| Comparison | Our Playwright scripts | AI browser agent | Official MCP server or API integration |
| --- | --- | --- | --- |
| How it works | [`browser.cjs`](browser.cjs) follows predefined steps. | A model reads the page and decides what to do next. | Use the provider's MCP server or build one with its official SDK or documented API. |
| Website changes | A renamed price field can break a lookup. | The agent may recognize a new layout but can misread it. | Page layout changes generally have no effect. API changes may require updates. |
| Price accuracy | Search reads the first baht amount on each card. | The agent can compare visible prices but may confuse a discount with the original price. | Structured price and variant fields remove ambiguity when the provider exposes them. |
| Variants and quantity | Adds one unit of the default option per call. | Can try to choose a size and set the quantity to three. | Requires an authorized cart operation that accepts a variant ID and quantity. |
| Access | Uses a local Chromium profile and manual sign-in. | Needs a browser session and a model that can operate it. | Requires provider support and permission for each shopping operation. |
| Running costs | Runs Chromium locally without extra model calls. | Browser actions add model calls and latency. | Costs depend on the provider's pricing and usage limits. |

## What if Lazada changes the CSS class for the sale price?

Suppose Lazada renames `.sale-price` to `.current-price`. Shoppers still see the same sale price next to a crossed-out original price.

| Approach | What happens | What to do |
| --- | --- | --- |
| Our Playwright scripts | If none of our selectors match, `get_product_details` times out. Search can still work because it reads the text on listing cards separately. | Inspect the price element, update the selector in [`browser.cjs`](browser.cjs), then test a discounted item to confirm we read the sale price. |
| AI browser agent | An agent using visible text or screenshots may still find the price. It could mistake the crossed-out original price for the sale price. | Check the result against the page. If the agent picks the wrong amount, give it a clearer rule for identifying the active price and retest. |
| Official MCP server or API integration | If the provider returns a structured sale price, a CSS rename has no effect on that field. | No change is needed for the CSS rename. If the provider later changes the response schema, update the field mapping and its tests. |

MCP defines how a client calls a tool. Whether a CSS change affects that tool depends on where it gets its data. An MCP server that reads the website can encounter the same issue as our scripts.
