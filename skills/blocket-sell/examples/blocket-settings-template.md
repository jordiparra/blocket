---
# Your Blocket seller profile
postnummer: "12345"
location: "Stockholm"

# Preferences
auto_copy_mode: false
language: "en"

# Optional defaults (leave empty to be asked each time)
default_condition: ""
default_delivery: ""
---

# Blocket User Settings

This file stores your Blocket seller preferences to save time on repeat listings.

## How to Use

1. Copy this file to `.claude/blocket.local.md` in your project directory
2. Edit the values above to match your information
3. The plugin will automatically use these settings when creating listings

## Fields

- **postnummer**: Swedish zip code (required for Blocket ads)
- **location**: City or area name (optional, improves ad visibility)
- **auto_copy_mode**: `true` to default to copy mode, `false` to use browser posting
- **language**: `"en"` for English ads, `"sv"` for Swedish ads
- **default_condition**: Pre-fill condition field (e.g., "good", "very good", "like new")
- **default_delivery**: Pre-fill delivery options (e.g., "pickup only", "shipping available")

## Privacy

This file contains personal information and should NOT be committed to git.
It's already included in `.gitignore` as `*.local.md`.

## Editing

Edit this file anytime to update your preferences. Changes take effect immediately.
