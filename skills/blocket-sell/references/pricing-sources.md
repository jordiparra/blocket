# Pricing Research Sources for Swedish Marketplace

This document explains which pricing sources work with automated fetching and the recommended strategy for pricing research.

## Supported Sources

### ✅ Tradera.com (Primary Source)

**Method:** WebFetch
**Reliability:** High
**URL Pattern:** `https://www.tradera.com/search?q=[item]`

**What you get:**
- Current auction listings with bids
- Buy Now prices
- Recently sold items
- Actual market prices (what people are paying)
- Wide range of electronics, clothing, furniture

**Example:**
```
WebFetch: https://www.tradera.com/search?q=iphone+16

Returns:
- iPhone 16 Pro Max 1TB: 13,999 kr (Buy Now)
- iPhone 16 Pro 512GB: 6,600 kr (Current bid)
- iPhone 16 256GB: 6,100-7,500 kr
```

**Why it works:** Tradera allows automated access to search results.

### ✅ General Web Search (Supplementary)

**Method:** WebSearch
**Reliability:** Medium
**Query Pattern:** `"[item] pris Sverige"` or `"[item] begagnad pris"`

**What you get:**
- Official retail prices from Apple, carriers, retailers
- General pricing context
- News about price changes
- Carrier deals and promotions

**Example:**
```
WebSearch: iPhone 16 pris Sverige

Returns:
- Apple Store: 11,495 SEK (new)
- Tre carrier: 14,376 kr (with subscription)
- General market context
```

**Limitation:** Returns informational content, not actual listings.

## Blocked Sources

### ❌ Blocket.se

**Status:** WebFetch blocked
**Alternative:** WebSearch returns only general info, not listings

Blocket blocks automated access to protect against scraping. You cannot fetch actual listing data programmatically.

**Workaround:** Use Tradera as proxy for Swedish used market prices, as both serve similar audiences.

### ❌ Prisjakt.nu

**Status:** WebFetch blocked
**Alternative:** WebSearch for retail pricing

Prisjakt blocks automated fetching. They have anti-scraping protections.

**Workaround:** Use WebSearch for general retail pricing from official sources (Apple Store, retailers, carriers).

## Recommended Pricing Strategy

### For Used Items

1. **Primary:** Fetch Tradera auction listings to find comparable used prices
   - What similar items have sold for
   - Current auction bids
   - Buy Now prices

2. **Context:** WebSearch for retail pricing
   - Official new price for comparison
   - Show buyers the "nypris" (new price) context

3. **Calculate:** Price tiers based on condition
   - **Low:** 40-50% of retail (if worn/old)
   - **Recommended:** 60-75% of retail (if good condition)
   - **High:** 75-85% of retail (if like new/recent)

### Example Workflow

For an iPhone 16 256GB in good condition:

```
1. WebSearch: "iPhone 16 256GB pris Sverige"
   → Result: New price ~12,495 SEK

2. WebFetch: https://www.tradera.com/search?q=iphone+16+256gb
   → Result: Used prices 6,100-7,500 kr

3. Calculate pricing tiers:
   - Low: 6,000 kr (48% of retail, competitive)
   - Recommended: 6,900 kr (55% of retail, fair)
   - High: 7,500 kr (60% of retail, excellent condition)
```

## Technical Details

### Why Some Sites Block WebFetch

Swedish marketplaces implement anti-scraping measures:
- Rate limiting
- User-agent detection
- CAPTCHA challenges
- Session requirements
- IP blocking

### Testing if a Site Works

Try WebFetch with a simple query:

```
WebFetch: https://example.com/search?q=test

Success: Returns HTML content with prices
Failure: "Claude Code is unable to fetch from..."
```

### Hook Configuration

The plugin's hooks auto-approve:
- WebFetch to tradera.com
- WebSearch for general pricing queries

Other domains will prompt for permission.

## Maintaining This Documentation

**Last tested:** 2026-02-22

If pricing sources change or new sources become available:
1. Test with WebFetch: `https://newsite.se/search?q=test`
2. Update this documentation
3. Update SKILL.md Step 2 with new sources
4. Update hook configuration if needed
5. Update README.md feature list

## Alternative Approaches

If automated fetching becomes unreliable:

1. **User-provided prices:** Ask user for pricing research results
2. **General estimation:** Use WebSearch for market context only
3. **Manual browsing:** Provide search URLs for user to check manually
4. **Historical data:** Maintain price database based on past listings

For now, **Tradera + WebSearch** provides reliable pricing research for the Swedish market.
