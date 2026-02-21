#!/usr/bin/env python3
"""
Blocket Ad Poster — Playwright automation script.

Opens a browser, navigates to Blocket's ad creation form, fills in all fields,
uploads images, and pauses for user review before submission.

Usage:
    python3 post_to_blocket.py /path/to/listing.json

The JSON file should contain:
{
    "title": "Item title",
    "price": 1500,
    "category_group": "Kläder, barnartiklar, sport",
    "huvudkategori": "Musikinstrument & studio",
    "underkategori": "Synthesizers & klaviaturer",
    "produktkategori": "Synthesizers",
    "condition": "Bra skick",
    "postnummer": "12030",
    "description": "Full description text...",
    "images": ["/path/to/image1.jpg", "/path/to/image2.jpg"]
}

Condition values (Skick dropdown):
  1 = Oanvänd
  2 = Mycket bra skick
  3 = Bra skick
  4 = Användbart skick

On first run, you'll need to log in via email + code or BankID.
The session is saved to ~/.blocket-session/ and reused on subsequent runs.

Selectors recorded via: playwright codegen https://www.blocket.se/create-item/start
Last updated: 2026-02-21
"""

import json
import sys
import os
from pathlib import Path

# Flush print output immediately (important when run from Claude Code)
os.environ["PYTHONUNBUFFERED"] = "1"

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout

# --- Configuration ---
SESSION_DIR = os.path.expanduser("~/.blocket-session")
BLOCKET_BASE = "https://www.blocket.se"

# --- Field alias mapping ---
# Maps listing JSON keys to Swedish form labels (case-insensitive).
# The script uses these to match listing fields against dynamic form labels.
FIELD_ALIASES = {
    "condition": "skick",
    "brand": "varumärke",
    "postnummer": "postnummer",
}


def load_listing(json_path: str) -> dict:
    """Load listing data from a JSON file."""
    path = Path(json_path)
    if not path.exists():
        print(f"Error: Listing file not found: {json_path}")
        sys.exit(1)

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    required_fields = ["title", "price", "description"]
    for field in required_fields:
        if field not in data:
            print(f"Error: Missing required field '{field}' in listing JSON")
            sys.exit(1)

    return data


def dismiss_cookie_banner(page):
    """Accept cookies if the banner appears. Retries a few times."""
    for attempt in range(3):
        # Try clicking "Godkänn alla" inside the cookie iframe
        try:
            cookie_frame = page.locator('iframe[title="Cookieinställningar"]')
            if cookie_frame.is_visible(timeout=2000):
                frame = cookie_frame.content_frame
                accept_btn = frame.get_by_role("button", name="Godkänn alla")
                accept_btn.wait_for(state="visible", timeout=3000)
                accept_btn.click()
                print("  Accepted cookies")
                page.wait_for_timeout(1500)
                return True
        except (PlaywrightTimeout, Exception):
            pass

        # Try searching all frames
        try:
            for frame in page.frames:
                try:
                    accept_btn = frame.get_by_role("button", name="Godkänn alla")
                    if accept_btn.is_visible(timeout=500):
                        accept_btn.click()
                        print("  Accepted cookies (frame search)")
                        page.wait_for_timeout(1500)
                        return True
                except (PlaywrightTimeout, Exception):
                    continue
        except Exception:
            pass

        if attempt < 2:
            page.wait_for_timeout(1000)

    # No cookie banner found or couldn't dismiss — that's OK, might not be showing
    return False


def dismiss_onboarding(page):
    """Dismiss any onboarding/tutorial overlays on the ad creation page."""
    try:
        for _ in range(5):
            nasta = page.get_by_role("button", name="Nästa")
            if nasta.is_visible(timeout=1000):
                nasta.click()
                page.wait_for_timeout(300)
            else:
                break
        kryss = page.get_by_role("button", name="Kryss")
        if kryss.is_visible(timeout=1000):
            kryss.click()
            page.wait_for_timeout(300)
    except (PlaywrightTimeout, Exception):
        pass


def check_login(page) -> bool:
    """Check if the user is currently logged in to Blocket."""
    try:
        page.goto(BLOCKET_BASE, wait_until="domcontentloaded", timeout=15000)
        dismiss_cookie_banner(page)
        login_link = page.get_by_role("link", name="Logga in")
        if login_link.is_visible(timeout=3000):
            return False
        return True
    except (PlaywrightTimeout, Exception):
        return False


def handle_login(page):
    """Navigate to login and wait for user to complete authentication."""
    print("\n" + "=" * 50)
    print("LOGIN REQUIRED")
    print("=" * 50)
    print("Please log in in the browser window.")
    print("(Email + code, or BankID)")
    print("Waiting for login to complete...")
    print("=" * 50 + "\n")

    # Navigate directly to login URL to bypass any overlays
    page.goto("https://www.blocket.se/auth/login", wait_until="domcontentloaded")
    dismiss_cookie_banner(page)

    # Wait for the user to complete login — up to 5 minutes
    try:
        page.wait_for_url(
            lambda url: "/logga-in" not in url and "login" not in url,
            timeout=300000,
        )
        print("Login successful!\n")
    except PlaywrightTimeout:
        print("Login timed out after 5 minutes. Please try again.")
        sys.exit(1)


def navigate_to_create_item(page):
    """Navigate to the ad creation page, handling login redirect if needed."""
    print("Navigating to ad creation page...")
    page.goto(BLOCKET_BASE, wait_until="domcontentloaded")
    page.wait_for_timeout(2000)
    dismiss_cookie_banner(page)

    # Click "Ny annons" link
    try:
        ny_annons = page.get_by_role("link", name="Ny annons")
        if ny_annons.is_visible(timeout=5000):
            ny_annons.click()
            page.wait_for_load_state("domcontentloaded")
            page.wait_for_timeout(3000)
    except (PlaywrightTimeout, Exception):
        # Fallback: navigate directly
        page.goto(BLOCKET_BASE + "/create-item/start", wait_until="domcontentloaded")
        page.wait_for_timeout(3000)

    # Check if we got redirected to login
    if "login" in page.url or "vend.se" in page.url or "authn" in page.url:
        print("  Login required for ad creation...")
        handle_login(page)
        page.goto(BLOCKET_BASE + "/create-item/start", wait_until="domcontentloaded")
        page.wait_for_timeout(3000)

    # Dismiss cookie banner on the create-item page
    dismiss_cookie_banner(page)
    dismiss_onboarding(page)

    print(f"  At: {page.url}")


def select_torget(page):
    """Select the 'Torget' (marketplace) ad type if the selection is shown.

    The create-item page shows ad type cards: Torget, Fordon, Bostad.
    For general items (not cars/property), we always pick Torget.

    IMPORTANT: These cards live inside a shadow DOM web component
    (<ad-insertion-frontpage-private-podlet-isolated>).
    Playwright's locator() pierces shadow DOMs automatically.
    The Torget card contains a <button> wrapping a hidden <form>
    that POSTs adType=recommerce to create the ad draft.
    """
    print("Selecting ad type...")
    page.wait_for_timeout(2000)

    # Try 1: Click the button containing the hidden recommerce form input.
    # This is the most precise selector — unique to the Torget card.
    try:
        torget_btn = page.locator("button:has(input[value='recommerce'])")
        if torget_btn.is_visible(timeout=3000):
            torget_btn.click()
            print("  Selected Torget (recommerce button)")
            page.wait_for_load_state("domcontentloaded")
            page.wait_for_timeout(3000)
            dismiss_cookie_banner(page)
            return True
    except (PlaywrightTimeout, Exception) as e:
        print(f"  Try 1 (recommerce button): {e}")

    # Try 2: Find the article containing "Torget" heading, click its button
    try:
        torget_article = page.locator("article").filter(has_text="Torget").first
        if torget_article.is_visible(timeout=2000):
            btn = torget_article.locator("button").first
            if btn.is_visible(timeout=1000):
                btn.click()
                print("  Selected Torget (article > button)")
            else:
                torget_article.click()
                print("  Selected Torget (article click)")
            page.wait_for_load_state("domcontentloaded")
            page.wait_for_timeout(3000)
            dismiss_cookie_banner(page)
            return True
    except (PlaywrightTimeout, Exception) as e:
        print(f"  Try 2 (article): {e}")

    # Try 3: Direct shadow DOM JS — submit the recommerce form
    try:
        clicked = page.evaluate("""() => {
            const podlet = document.querySelector('ad-insertion-frontpage-private-podlet-isolated');
            if (!podlet || !podlet.shadowRoot) return 'no-podlet';
            // Submit the form directly
            const form = podlet.shadowRoot.querySelector('form[action*="create"]');
            if (form) {
                const input = form.querySelector('input[value="recommerce"]');
                if (input) { form.submit(); return 'form-submitted'; }
            }
            // Fallback: click the card div
            const h3s = podlet.shadowRoot.querySelectorAll('h3');
            for (const h3 of h3s) {
                if (h3.textContent.trim() === 'Torget') {
                    const card = h3.closest('div[class*="cursor-pointer"]');
                    if (card) { card.click(); return 'card-clicked'; }
                    const article = h3.closest('article');
                    if (article) { article.querySelector('button')?.click(); return 'button-clicked'; }
                }
            }
            return null;
        }""")
        if clicked and clicked not in ('no-podlet', None):
            print(f"  Selected Torget (shadow DOM JS: {clicked})")
            page.wait_for_load_state("domcontentloaded")
            page.wait_for_timeout(3000)
            dismiss_cookie_banner(page)
            return True
        elif clicked == 'no-podlet':
            print("  No ad-insertion podlet found — page may already be past ad type selection")
    except Exception as e:
        print(f"  Try 3 (shadow JS): {e}")

    print("  Torget selection not shown — skipping")
    return False


def select_category(page, listing: dict):
    """Select categories via cascading <select> dropdowns.

    The form has a Huvudkategori dropdown that may reveal Underkategori
    and Produktkategori dropdowns after selection. This function
    adaptively reads available dropdowns and matches category values
    from the listing using flexible text matching.

    Listing fields tried in order: category_group, huvudkategori,
    underkategori, produktkategori. Each is matched against the next
    unfilled dropdown's options.
    """
    print("Selecting category...")
    page.wait_for_timeout(2000)
    print(f"  Current URL: {page.url}")

    # Gather all category values from the listing, in order
    category_values = []
    for key in ["category_group", "huvudkategori", "underkategori", "produktkategori"]:
        val = listing.get(key, "")
        if val:
            category_values.append((key, val))

    if not category_values:
        print("  No category values in listing — skipping")
        return

    # Iteratively find unfilled dropdowns and match category values
    for round_num in range(len(category_values) + 1):
        page.wait_for_timeout(1500)

        # Find all visible <select> dropdowns
        selects = page.locator("select").all()
        unfilled = None
        unfilled_label = ""
        for sel in selects:
            try:
                if not sel.is_visible():
                    continue
                val = sel.evaluate("el => el.value")
                if val == "0" or val == "":
                    # Get this dropdown's label
                    unfilled_label = sel.evaluate(
                        "el => el.labels?.[0]?.textContent?.trim() || el.getAttribute('aria-label') || ''"
                    )
                    unfilled = sel
                    break
            except Exception:
                continue

        if not unfilled or not category_values:
            break

        # Read the dropdown's options
        option_list = unfilled.evaluate("""el => {
            return Array.from(el.options).map(o => ({
                text: o.textContent.trim(),
                value: o.value
            })).filter(o => o.value && o.value !== '0');
        }""")

        print(f"  Dropdown '{unfilled_label[:40]}' options: {[o['text'] for o in option_list]}")

        # Try to match each category value against the options
        matched = False
        for i, (key, cat_val) in enumerate(category_values):
            match = _find_best_option_match(cat_val, option_list)
            if match:
                unfilled.select_option(match["value"])
                print(f"  Selected '{match['text']}' (from {key}='{cat_val}')")
                category_values.pop(i)
                matched = True
                page.wait_for_timeout(1000)
                break

        if not matched:
            print(f"  Could not match any category value against dropdown options")
            print(f"  Remaining values: {[(k, v) for k, v in category_values]}")
            break


def _find_best_option_match(target: str, options: list[dict]) -> dict | None:
    """Find the best matching option for a target text.

    Tries, in order:
    1. Exact case-insensitive match
    2. Substring containment (either direction)
    3. Significant word overlap (ignoring common Swedish words)
    """
    target_lower = target.lower()
    skip_words = {"och", "med", "för", "&", "i", "på", "av", "den", "det"}

    # 1. Exact match
    for opt in options:
        if opt["text"].lower() == target_lower:
            return opt

    # 2. Substring (either direction)
    for opt in options:
        opt_lower = opt["text"].lower()
        if target_lower in opt_lower or opt_lower in target_lower:
            return opt

    # 3. Significant word overlap
    target_words = set(target_lower.replace(",", "").replace("&", "").split()) - skip_words
    best_match = None
    best_overlap = 0
    for opt in options:
        opt_words = set(opt["text"].lower().replace(",", "").replace("&", "").split()) - skip_words
        overlap = len(target_words & opt_words)
        if overlap > best_overlap:
            best_overlap = overlap
            best_match = opt
    if best_overlap >= 1:
        return best_match

    return None


def fill_form(page, listing: dict):
    """Fill in all ad creation form fields.

    Handles both fixed fields (title, description, price) and dynamic
    fields that appear based on category selection (skick, varumärke, etc.).
    Dynamic fields are matched by label against listing keys and aliases.
    """
    print("Filling form fields...")

    # --- Fixed text/number fields ---
    fixed_fields = [
        ("Annonsrubrik", listing.get("title", ""), "Title"),
        ("Beskrivning", listing.get("description", ""), "Description"),
        ("Pris", str(listing.get("price", "")), "Price"),
        ("Postnummer", str(listing.get("postnummer", "")), "Postnummer"),
    ]
    for label, value, display_name in fixed_fields:
        if not value:
            continue
        preview = value[:80] + "..." if len(value) > 80 else value
        print(f"  {display_name}: {preview}")
        try:
            field = page.get_by_label(label)
            field.click()
            field.fill(value)
        except (PlaywrightTimeout, Exception):
            print(f"  Note: Could not fill {display_name} — please fill in manually")

    # --- Dynamic dropdowns (Skick, Varumärke, and any others) ---
    fill_dynamic_dropdowns(page, listing)

    # --- Image Upload ---
    images = listing.get("images", [])
    if images:
        valid_images = [img for img in images if Path(img).exists()]
        if valid_images:
            print(f"  Uploading {len(valid_images)} image(s)...")
            try:
                file_input = page.locator('input[type="file"]').first
                file_input.set_input_files(valid_images)
                page.wait_for_timeout(3000)
                print(f"  Uploaded {len(valid_images)} image(s)")
            except (PlaywrightTimeout, Exception):
                print("  Note: Could not auto-upload images — please upload manually")
        else:
            missing = [img for img in images if not Path(img).exists()]
            print(f"  Warning: Image files not found: {missing}")


def fill_dynamic_dropdowns(page, listing: dict):
    """Scan for any unfilled <select> dropdowns and try to fill them.

    Matches dropdown labels against listing keys using both direct key
    names and the FIELD_ALIASES mapping. For each match, uses flexible
    text matching to find the best option.

    This handles dynamic fields like Skick (condition), Varumärke (brand),
    and any other dropdowns that appear based on category selection.
    """
    # Build a lookup of listing values by normalized label
    # e.g. {"skick": "Mycket bra skick", "varumärke": "Fujifilm", ...}
    label_values = {}
    for key, val in listing.items():
        if not val or key in ("images", "title", "description", "price"):
            continue
        # Add the key itself as a potential label match
        label_values[key.lower()] = str(val)
        # Add alias if one exists
        alias = FIELD_ALIASES.get(key, "")
        if alias:
            label_values[alias.lower()] = str(val)

    # Find all visible <select> dropdowns that are still unfilled
    selects = page.locator("select").all()
    for sel in selects:
        try:
            if not sel.is_visible():
                continue
            current_val = sel.evaluate("el => el.value")
            if current_val and current_val != "0" and current_val != "":
                continue  # Already filled (category dropdowns etc.)

            # Get the dropdown's label
            label = sel.evaluate(
                "el => el.labels?.[0]?.textContent?.trim() || el.getAttribute('aria-label') || ''"
            )
            if not label:
                continue

            # Normalize the label for matching (take first word before any extra text)
            label_lower = label.lower().split("\n")[0].strip()
            # Also extract just the first word for matching
            label_first_word = label_lower.split()[0] if label_lower else ""

            # Try to find a matching value in the listing
            matched_value = None
            for listing_label, listing_val in label_values.items():
                if listing_label in label_lower or label_first_word == listing_label:
                    matched_value = listing_val
                    break

            if not matched_value:
                print(f"  Dropdown '{label[:30]}' — no matching value in listing")
                continue

            # Read dropdown options and find best match
            option_list = sel.evaluate("""el => {
                return Array.from(el.options).map(o => ({
                    text: o.textContent.trim(),
                    value: o.value
                })).filter(o => o.value && o.value !== '0' && o.value !== '');
            }""")

            match = _find_best_option_match(matched_value, option_list)
            if match:
                sel.select_option(match["value"])
                print(f"  {label[:30]}: selected '{match['text']}' (from '{matched_value}')")
            else:
                print(f"  {label[:30]}: no option matched '{matched_value}'")
                print(f"    Available: {[o['text'] for o in option_list[:10]]}")

        except Exception as e:
            print(f"  Error processing dropdown: {e}")


def wait_for_review(page):
    """Keep browser open for user to review and publish."""
    print("\n" + "=" * 50)
    print("REVIEW YOUR LISTING")
    print("=" * 50)
    print("The form has been filled in.")
    print("Review, adjust, and publish in the browser.")
    print("Browser will stay open for 5 minutes.")
    print("=" * 50)

    page.wait_for_timeout(300000)


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 post_to_blocket.py <listing.json>")
        print("")
        print("Required fields: title, price, description")
        print("Optional: category_group, huvudkategori, underkategori,")
        print("          produktkategori, condition, postnummer, images[]")
        sys.exit(1)

    listing = load_listing(sys.argv[1])

    print("\n" + "=" * 50)
    print("BLOCKET AD POSTER")
    print("=" * 50)
    print(f"Item: {listing['title']}")
    print(f"Price: {listing['price']} kr")
    if listing.get("postnummer"):
        print(f"Postnummer: {listing['postnummer']}")
    print("=" * 50 + "\n")

    with sync_playwright() as p:
        os.makedirs(SESSION_DIR, exist_ok=True)

        # Clean up stale lock from a previous crashed session
        lock_file = os.path.join(SESSION_DIR, "SingletonLock")
        if os.path.exists(lock_file):
            try:
                os.remove(lock_file)
            except OSError:
                pass

        browser = p.chromium.launch_persistent_context(
            user_data_dir=SESSION_DIR,
            headless=False,
            viewport={"width": 1280, "height": 900},
            locale="sv-SE",
            timezone_id="Europe/Stockholm",
        )

        page = browser.pages[0] if browser.pages else browser.new_page()

        try:
            # Step 1: Check login
            if not check_login(page):
                handle_login(page)
            else:
                print("Already logged in!\n")

            # Step 2: Navigate to create-item page
            navigate_to_create_item(page)

            # Step 3: Select Torget ad type (if the selection is shown)
            select_torget(page)

            # Step 4: Select category
            select_category(page, listing)

            # Step 5: Fill form fields
            fill_form(page, listing)

            # Step 6: Let user review and publish
            wait_for_review(page)

        except KeyboardInterrupt:
            print("\nCancelled by user.")
        except Exception as e:
            print(f"\nError: {e}")
            print("The browser will stay open so you can complete the form manually.")
            wait_for_review(page)
        finally:
            browser.close()

    print("Done!")


if __name__ == "__main__":
    main()
