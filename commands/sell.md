---
description: Sell an item on Blocket — analyzes photos, researches pricing, generates ad, and posts
argument-hint: [--copy] <image-path or description>
allowed-tools: [Read, WebSearch, WebFetch, Bash, Glob, Grep]
---

# Sell on Blocket

The user wants to sell an item on Blocket. Activate the blocket-sell skill and follow its complete workflow.

The user invoked this command with: $ARGUMENTS

## Mode Detection

Check if `$ARGUMENTS` contains `--copy`:
- If `--copy` is present: **Copy mode** — generate the listing and copy to clipboard only. Do not launch Playwright.
- If `--copy` is absent: **Post mode (default)** — generate the listing, then use the Playwright script to open a browser and fill in the Blocket form.

Remove the `--copy` flag from arguments before processing the rest as the item input.

## Input Handling

After removing any flags, the remaining `$ARGUMENTS` may contain:
- A file path to an image — read and analyze the image to identify the item
- A text description — use as the starting point for item identification
- Nothing — ask the user to provide a photo (drag and drop) or describe the item

## Execution

Follow the blocket-sell skill workflow steps 1-7.

In post mode (default), after generating and confirming the listing, run:
```bash
${CLAUDE_PLUGIN_ROOT}/.venv/bin/python3 ${CLAUDE_PLUGIN_ROOT}/scripts/post_to_blocket.py /tmp/blocket_listing.json
```

In copy mode, after generating the listing, copy to clipboard and confirm:
```bash
pbcopy < /tmp/blocket_listing_text.txt
```
Then provide the link to https://www.blocket.se/skapaannons
