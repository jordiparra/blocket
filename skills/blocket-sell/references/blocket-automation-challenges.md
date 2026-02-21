# Blocket Automation Challenges

Reference document for understanding and debugging Playwright automation against Blocket's ad creation flow. Written after reverse-engineering the site's DOM structure.

## Core Concepts

### 1. Shadow DOM Web Components

Blocket uses **Web Components with Shadow DOM** for key page sections. These are custom HTML elements (e.g. `<ad-insertion-frontpage-private-podlet-isolated>`, `<finn-topbar>`, `<finn-footer>`) that encapsulate their internal DOM tree behind a shadow root.

**Why this matters:**
- `document.querySelector()` and `querySelectorAll()` cannot see into shadow roots
- `page.evaluate()` with standard DOM traversal misses all shadow DOM content
- Elements inside shadow DOM are invisible to CSS selectors applied from outside
- A page can appear fully rendered visually while `document.body.querySelectorAll('*')` returns almost nothing of substance

**How to handle it:**
- Playwright's `page.locator()` **pierces open shadow DOMs** automatically — always prefer `locator()` over `query_selector()` or `evaluate()`
- When you must use JS (`page.evaluate()`), access shadow roots explicitly: `element.shadowRoot.querySelector(...)`
- To discover shadow DOM elements, enumerate them: `document.querySelectorAll('*')` and check each for `.shadowRoot`

**Example:**
```python
# This FAILS — can't see inside shadow DOM:
page.query_selector("h3:has-text('Torget')")

# This WORKS — locator pierces shadow DOM:
page.locator("h3:has-text('Torget')")

# This WORKS — explicit shadow root traversal:
page.evaluate("""
    document.querySelector('ad-insertion-frontpage-private-podlet-isolated')
        .shadowRoot.querySelector('h3')
""")
```

### 2. Non-Semantic Interactive Elements

The ad type selection cards (Torget, Fordon, Bostad) use plain `<div>` elements with CSS `cursor: pointer` instead of semantic `<a>` or `<button>` elements. React click handlers are attached via the virtual DOM, not via HTML attributes.

**Why this matters:**
- `get_by_role("button")` and `get_by_role("link")` won't find them
- `querySelectorAll('a, button, [role="button"]')` returns nothing useful
- There are no `onclick`, `href`, or `role` attributes to target

**How to handle it:**
- Look for **hidden form elements** inside the cards — these carry the actual navigation payload (e.g. `<input type="hidden" value="recommerce" name="adType">`)
- Use CSS class hints like `cursor-pointer` to identify clickable containers
- Use `window.getComputedStyle(el).cursor === 'pointer'` in JS to find clickable elements programmatically
- Target the structural markup: `<article>`, `<h3>` headings, or description `<p>` tags that uniquely identify each card

**Example — the Torget card structure:**
```html
<div class="cursor-pointer ...">         <!-- card container, React click handler -->
  <article>
    <h3>Torget</h3>
    <button type="button">               <!-- NOT type="submit" -->
      <span class="inset-0 absolute">    <!-- full-card click overlay -->
      <form action="...api/create" method="POST">
        <input type="hidden" value="recommerce" name="adType">
      </form>
      <p>Kläder, barnartiklar, sport & fritid...</p>
    </button>
  </article>
</div>
```

Best selector: `page.locator("button:has(input[value='recommerce'])")`

### 3. Cookie Consent Iframe Overlay

Blocket uses SourcePoint for cookie consent, rendered as an `<iframe>` with `title="Cookieinställningar"` that overlays the entire viewport. It blocks all interaction with the page underneath.

**Why this matters:**
- All clicks go to the iframe overlay instead of page content
- `force=True` on Playwright clicks bypasses the overlay but often clicks the wrong element
- The iframe may or may not appear depending on whether cookies were already accepted in a previous session
- The iframe can re-appear on navigation to a new page within the same session

**How to handle it:**
- Use `page.frame_locator("iframe[title='Cookieinställningar']")` to access the iframe content
- Click "Godkann alla" button inside the iframe: `frame.get_by_role("button", name="Godkann alla")`
- Use persistent browser sessions (`launch_persistent_context`) to avoid repeated cookie prompts
- Always attempt cookie dismissal after navigation, but don't fail if the banner isn't present
- As a fallback, iterate `page.frames` and search each one

### 4. Podlet Architecture

Blocket uses a **micro-frontend / podlet architecture** (via Podium). Different sections of the page are independent web components loaded as "podlets":

- `ad-insertion-frontpage-private-podlet-isolated` — ad type cards (Torget/Fordon/Bostad)
- `myadssummarypodlet-isolated` — recent drafts summary
- `broadcast-podlet-isolated` — system announcements
- `finn-topbar` / `finn-footer` — shared navigation

Each podlet is isolated in its own shadow DOM with its own styles and scripts. This means:
- Page content loads asynchronously — elements may not exist immediately after `wait_until="networkidle"`
- Different podlets may render at different times
- The page can appear "loaded" while key content is still being hydrated

**How to handle it:**
- Add explicit waits after navigation (`page.wait_for_timeout(3000+)`)
- Wait for specific elements to appear rather than relying on page load events
- Check for the specific podlet element before trying to interact with its contents

### 5. Form Labels with Injected Banner Text

Dropdown `<select>` labels on the category selection page include injected promotional text. For example, the "Huvudkategori" label actually renders as `"HuvudkategoriNu har Blocket andrat kategorier..."`.

**Why this matters:**
- `page.get_by_label("Huvudkategori")` with exact matching will fail
- The label text may change if the banner text is updated

**How to handle it:**
- Use `exact=False` for label matching: `page.get_by_label("Huvudkategori", exact=False)`
- Fallback: iterate all `<select>` elements and check their associated `<label>` text with partial matching

### 6. Dropdown Values are Numeric IDs

Category dropdowns use numeric IDs as `<option>` values, not human-readable strings.

**Example:** "Foto & kamera" = `"93"`, "Objektiv" = `"3904"`

**How to handle it:**
- Don't hardcode numeric values — they could change
- Match by option text content instead: iterate `<option>` elements, match by `innerText`, then use the corresponding `value`
- Use `select_option(label="Foto & kamera")` which matches visible text

### 7. Login Session Persistence

Blocket uses OAuth/BankID authentication. The session is stored in browser cookies and local storage.

**How to handle it:**
- Use `launch_persistent_context(user_data_dir=SESSION_DIR)` to persist the browser profile
- Check login state by visiting the homepage and looking for "Logga in" link
- Handle redirect to login pages (URLs containing "login", "vend.se", "authn")
- First-run authentication requires manual user intervention (BankID)
- Sessions expire — always check and handle the login redirect gracefully

## Diagnostic Approach

When something stops working, follow this checklist:

1. **Take a screenshot** (`page.screenshot()`) to see what the user sees
2. **Check the URL** — did the page redirect to login or an error page?
3. **Enumerate shadow DOMs** — new podlets may have been added or renamed:
   ```python
   page.evaluate("Array.from(document.querySelectorAll('*')).filter(el => el.shadowRoot).map(el => el.tagName)")
   ```
4. **Dump text content from shadow roots** — verify the expected text is still present
5. **Check for cursor:pointer elements** — the actual clickable elements may have changed structure
6. **Look for hidden form inputs** — the navigation payload (like `adType=recommerce`) may have changed values
7. **Check iframe overlays** — new consent/overlay iframes may have been added
8. **Verify dropdown option values** — category IDs may have been renumbered

## Key Selectors (as of 2026-02)

These are the working selectors discovered through reverse-engineering. They may break if Blocket updates their DOM.

| Element | Selector | Notes |
|---------|----------|-------|
| Cookie accept | `iframe[title="Cookieinställningar"]` > `button "Godkann alla"` | Inside iframe |
| Torget card | `button:has(input[value='recommerce'])` | Inside shadow DOM |
| Fordon card | `a[href*="vertical/mobility"]` | Inside shadow DOM |
| Category group buttons | `get_by_role("button")` | Match by text content |
| Huvudkategori dropdown | `get_by_label("Huvudkategori", exact=False)` | Label has injected text |
| Underkategori dropdown | `get_by_label("Underkategori")` | Appears after huvudkategori selection |
| Title field | `get_by_role("textbox", name="Annonsrubrik")` | |
| Description field | `get_by_role("textbox", name="Beskrivning")` | |
| Price field | `get_by_role("spinbutton", name="Pris")` | |
| Postnummer field | `get_by_role("spinbutton", name="Postnummer")` | |
| Condition dropdown | `get_by_label("Skick")` | Values: 1=Oanvand, 2=Mycket bra, 3=Bra, 4=Anvandbart |
