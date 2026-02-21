---
name: blocket-sell
description: |
  Use this skill when the user wants to sell something on Blocket, create a Blocket ad,
  list an item on Blocket, write a Blocket listing, price an item for Blocket, or check
  how much something is worth on Blocket. Also triggers on Swedish phrases like "sälja
  på Blocket", "skapa en Blocket-annons", "lägga upp på Blocket", or "vad är detta
  värt på Blocket".

  <example>I want to sell this camera on Blocket</example>
  <example>Help me create a Blocket listing for these shoes</example>
  <example>What's this worth on Blocket? [with image]</example>
  <example>Hjälp mig sälja min cykel på Blocket</example>

  Provides a complete workflow: item identification, pricing research, ad generation,
  and automated posting via Playwright.
permissions:
  - tool: Read
    prompt: Read reference files for categories and ad-writing guidelines, user-provided item images, and optional settings file at .claude/blocket.local.md
  - tool: WebSearch
    prompt: Search for general pricing data and retail prices for items in Sweden
  - tool: WebFetch
    prompt: Fetch pricing information from Tradera (tradera.com) auction listings
  - tool: Bash
    prompt: Create listing JSON files, run Python posting script at ${CLAUDE_PLUGIN_ROOT}/scripts/post_to_blocket.py, and copy text to clipboard with pbcopy
  - tool: Write
    prompt: Write listing JSON files to /tmp/blocket_listing.json and optionally create settings file at .claude/blocket.local.md to save user preferences
---

# Blocket Seller Skill

Sell items on Blocket by analyzing item images, researching market pricing, generating ad copy in English, and automating the posting process via Playwright.

## Important Context

- Blocket has NO public API for creating listings.
- **Default mode:** After generating the listing, use the Playwright script at `${CLAUDE_PLUGIN_ROOT}/scripts/post_to_blocket.py` to open a browser, fill in the Blocket form, and pause before submit.
- **Copy mode (`--copy`):** Just generate the listing text and copy to clipboard via `pbcopy`. No browser.
- Ad text is written in English.

## Workflow

Follow these steps in order when the user wants to sell an item.

### Step 0: Load User Settings (if available)

Check if `.claude/blocket.local.md` exists in the project directory. If it does:
1. Read the file using the Read tool
2. Parse the YAML frontmatter to extract:
   - `postnummer` (Swedish zip code)
   - `location` (city name)
   - `auto_copy_mode` (default to copy vs post)
   - Any other user preferences
3. Use these values as defaults throughout the workflow
4. Skip asking for information that's already in settings

If the file doesn't exist or is missing required fields:
- Proceed to collect information from the user
- After completing the listing, offer to save their information to `.claude/blocket.local.md` for future use
- Explain: "I can save your postnummer and preferences so you don't need to enter them each time. Would you like me to create a settings file?"

**Settings file template:**
```markdown
---
postnummer: "12345"
location: "Stockholm"
auto_copy_mode: false
language: "en"
---

# Blocket User Settings

Your saved preferences for Blocket listings.
Edit this file to change defaults.
```

### Step 1: Collect Item Information

If the user has provided images, analyze them to identify:
- What the item is (brand, model, type)
- Visible condition (new, good, used, worn)
- Any distinguishing features, color, size, or accessories
- Any text, labels, or markings visible in the images

If no images are provided, ask the user to provide at least one photo of the item, or describe it in detail.

Ask the user for information that cannot be determined from the images:
- **Postnummer** (Swedish zip code) -- required for Blocket ads (skip if already loaded from settings)
- **Location/city** -- optional but helpful (skip if already in settings)
- **Condition details** not visible in photos (e.g., "works perfectly", "battery replaced recently")

Only follow up with additional questions if needed:
- Original purchase price (useful for pricing context)
- Any defects or issues not visible in photos
- Reason for selling (optional, can strengthen ad copy)

### Step 2: Research Pricing

**Always:**
1. **Check Tradera for used prices:** WebFetch `https://www.tradera.com/search?q=[item+name+brand+model]` to find actual auction listings, sold prices, and Buy Now prices. This is your primary pricing source.

**Only if item is still sold new:**
2. **Quick retail price lookup:** WebSearch for `"[item name] [brand] [model] pris Sverige"` to find the current new retail price. This provides "nypris" (new price) context for the ad.

From the results, extract:
- Used price range from Tradera (lowest, highest, median)
- New retail price (if still available)
- How quickly similar items sell (demand signal)

Compile three pricing tiers:
- **Low:** Competitive price for quick sale (typically 40-60% of retail)
- **Recommended:** Fair market value based on condition (60-75% of retail)
- **High:** Optimistic price for excellent condition (75-85% of retail)

Present all three to the user with brief reasoning based on Tradera data and condition.

### Step 3: Determine Category

Read `${CLAUDE_PLUGIN_ROOT}/skills/blocket-sell/references/blocket-categories.md` to find the most appropriate Blocket category and subcategory. Present the suggestion and allow the user to override.

### Step 4: Generate the Ad

Read `${CLAUDE_PLUGIN_ROOT}/skills/blocket-sell/references/ad-writing-guide.md` for ad copy conventions.

Generate a complete Blocket listing in English:

**Title (max 60 characters):**
- Include brand/model when applicable
- Be specific and searchable
- Capitalize first letter only
- No ALL CAPS or excessive punctuation

**Description (100-300 words, in English):**
- Open with 1-2 sentences describing what the item is
- Include condition, any defects, and positive features
- Mention the new retail price from Prisjakt (e.g., "New price: X kr on Prisjakt") so buyers see the value
- Include practical details: size, dimensions, compatibility
- End with logistics: pickup location or shipping willingness
- Use line breaks for readability

### Step 5: Present the Listing

Format the output as a clearly separated block:

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
BLOCKET AD
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TITLE: [Title]
PRICE: [Price] kr
CATEGORY: [Category] > [Subcategory]
POSTNUMMER: [Zip code]

DESCRIPTION:
[English description text]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

Also show the pricing research summary (low / recommended / high) with reasoning.

### Step 6: Offer Refinement

Ask the user if they want to:
- Adjust the price
- Modify the description
- Change the category

If changes are requested, regenerate only the affected parts and present the updated listing.

### Step 7: Post or Copy

**Default (Playwright posting):**

After the user confirms the listing, save the listing data as JSON to a temporary file and run the Playwright script:

```bash
cat << 'LISTING_EOF' > /tmp/blocket_listing.json
{
  "title": "[title]",
  "price": [price],
  "category_group": "[top-level group button text]",
  "huvudkategori": "[huvudkategori option text]",
  "underkategori": "[underkategori option text]",
  "produktkategori": "[produktkategori option text]",
  "condition": "[condition: Nytt skick/Mycket bra skick/Bra skick/Okej skick]",
  "brand": "[brand name, if applicable — matched against Varumärke dropdown]",
  "postnummer": "[zip code]",
  "description": "[full description]",
  "images": ["[path1]", "[path2]"]
}
LISTING_EOF
${CLAUDE_PLUGIN_ROOT}/.venv/bin/python3 ${CLAUDE_PLUGIN_ROOT}/scripts/post_to_blocket.py /tmp/blocket_listing.json
```

The script will:
1. Open a browser with saved session (or prompt for login on first use)
2. Navigate to the ad creation form
3. Fill in all fields and upload images
4. Pause for user review before submitting
5. User reviews in browser and publishes manually

**Copy mode (`--copy` flag):**

Copy the listing text to clipboard:
```bash
cat << 'LISTING_EOF' | pbcopy
[title]
[price] kr
[description]
LISTING_EOF
```

Confirm clipboard copy and provide link: https://www.blocket.se

## Key Principles

- Be honest about condition. Exaggerating leads to disputes.
- When pricing, err slightly low rather than high. Items priced competitively sell faster.
- Always include pickup/shipping info in the description.
- Never auto-submit the ad. Always pause for user review.
- The Playwright script uses the plugin's bundled venv at `${CLAUDE_PLUGIN_ROOT}/.venv/`. If missing, set up with: `cd ${CLAUDE_PLUGIN_ROOT} && python3 -m venv .venv && .venv/bin/pip install playwright && .venv/bin/playwright install chromium`
