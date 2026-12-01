---
name: website-qc-audit
description: Comprehensive website Quality Control (QC) audit framework covering Core Web Vitals, WCAG Level AAA (7.0:1) contrast, mobile responsiveness, Schema.org @graph consolidation, technical SEO, and live multi-platform verification.
---

# Website Quality Control (QC) Master Audit Framework

Use this skill whenever auditing, testing, or certifying a production or staging website for cleanliness, code speed, image optimization, text visibility, mobile responsiveness, and SEO compliance.

Trigger on: *"QC my website"*, *"run full QC"*, *"audit website"*, *"check contrast, speed, SEO, schema, and mobile"*.

---

## 1. Core Speed & LCP Optimization Protocol

### A. Preload & Critical Resource Alignment
- **Zero Phantom Preloads:** Every `<link rel="preload">` in `<head>` MUST match the exact `src` of a critical element rendered in the initial viewport.
  ```html
  <!-- CORRECT: Preload matches the actual LCP image in #hero -->
  <link rel="preload" as="image" href="/path/to/hero.webp" fetchpriority="high">
  ```
- **LCP Image Configuration:** The hero image must NEVER have `loading="lazy"`. It must explicitly declare `fetchpriority="high"` and explicit `width` and `height` dimensions to prevent Cumulative Layout Shift (CLS).

### B. Font Self-Hosting & Zero 3rd-Party Roundtrips
- **Self-Hosted Local Fonts Only:** Never load Google Fonts or third-party fonts via external `<link rel="stylesheet">` if local `.woff2` files are already bundled in the project.
- **Remove Redundant Calls:** Delete all `fonts.googleapis.com` and `fonts.gstatic.com` links and preconnect tags.
- **Preload Critical Subsets:** Preload only the primary heading and body `.woff2` files:
  ```html
  <link rel="preload" href="/fonts/primary.woff2" as="font" type="font/woff2" crossorigin>
  ```

### C. Script & Stylesheet Hygiene
- All non-critical JavaScript files must use `defer` or `type="module"`.
- Ensure critical CSS payload is minified and compressed with Brotli/Gzip over the wire.

---

## 2. WCAG Level AAA (7.0:1) Color Contrast Protocol

### Contrast Ratio Standard
- **Normal Text (< 18pt / 24px):** MUST achieve at least **7.0:1** contrast against its background for Level AAA compliance.
- **Large Text (≥ 18pt / 24px regular or ≥ 14pt / 18.66px bold):** MUST achieve at least **4.5:1** contrast.

### Standard Color Calibration Matrix
| Surface | Text Role | Compliant Hex | Minimum Contrast | Level |
| :--- | :--- | :--- | :---: | :---: |
| **Light (`#FFFFFF` / `#FAFAFA`)** | Charcoal Primary Text | `#2B2D31` | **13.2:1** | AAA |
| **Light (`#FFFFFF` / `#FAFAFA`)** | Terracotta Copper | `#9E3F23` | **6.31:1 (6.58:1 on White)** | AA (Large/Bold AAA) |
| **Light (`#FFFFFF` / `#FAFAFA`)** | Neutral Slate / Subtitles | `#55555A` | **7.10:1** | AAA |
| **Dark (`#2B2D31`)** | Ivory Primary Text | `#FAFAFA` | **13.2:1** | AAA |
| **Dark (`#2B2D31`)** | Luminous Warm Peach Kicker | `#F9C5AD` | **8.94:1** | AAA |
| **Dark (`#2B2D31`)** | Warm Peach Title Accent | `#F7A984` | **7.52:1** | AAA |
| **Dark (`#2B2D31`)** | Muted Footer Links | `#C9CFD6` | **8.79:1** | AAA |
| **Modal Form Surfaces** | Input Placeholders & Labels | `rgba(13, 27, 36, 0.72)` | **7.41:1** | AAA |

### CTA Button Gradient Rules
- If CTA buttons use a gradient with white text (`#FFFFFF`), the starting color must have a luminance yielding ≥ 4.5:1 contrast across the entire gradient face (e.g. `linear-gradient(135deg, #D6754D 0%, #9E3F23 100%)`).

---

## 3. Mobile Responsiveness & Touch Architecture

### A. Viewport & Safe Area Configuration
```html
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
```
- Use `env(safe-area-inset-bottom)` and `env(safe-area-inset-top)` on sticky footers, drawers, and floating CTAs to prevent overlap with iOS home indicators and notches.

### B. Touch Target Standards
- **Primary Buttons & Toggles:** Minimum bounding box of **44×44px** (Apple HIG) or **48×48px** (Google Material).
- **Small Indicator Dots / Toggles:** If visual elements are small (e.g. 8×8px carousel dots), expand the touch target using a transparent pseudo-element:
  ```css
  .dot-btn {
    position: relative;
    width: 8px;
    height: 8px;
  }
  .dot-btn::after {
    content: '';
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    width: 36px;
    height: 36px;
  }
  ```

### C. Form Inputs on Mobile
- Form inputs (`<input>`, `<select>`, `<textarea>`) MUST specify `font-size: 16px` (or `1rem`) to prevent iOS Safari from automatically zooming into the page on focus.

### D. Horizontal Overflow
- Enforce `overflow-x: hidden` on root/body.
- Carousels must use native touch scroll-snapping:
  ```css
  .track {
    display: flex;
    overflow-x: auto;
    scroll-snap-type: x mandatory;
    -webkit-overflow-scrolling: touch;
    scrollbar-width: none;
  }
  ```

---

## 4. Technical SEO & Schema.org Architecture

### A. Single Unified Schema `@graph`
- Never output multiple disconnected `<script type="application/ld+json">` tags that redefine the same entity.
- Consolidate all structured data into a single unified `@graph`:
  ```json
  {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": ["RealEstateAgent", "Organization"],
        "@id": "https://domain.com/#organization",
        "name": "Brand",
        "hasOfferCatalog": { "@id": "https://domain.com/#catalog" }
      },
      {
        "@type": "WebSite",
        "@id": "https://domain.com/#website",
        "publisher": { "@id": "https://domain.com/#organization" }
      },
      {
        "@type": "WebPage",
        "@id": "https://domain.com/#webpage",
        "isPartOf": { "@id": "https://domain.com/#website" },
        "about": { "@id": "https://domain.com/#organization" }
      },
      {
        "@type": "Service",
        "@id": "https://domain.com/#service",
        "provider": { "@id": "https://domain.com/#organization" }
      },
      {
        "@type": "OfferCatalog",
        "@id": "https://domain.com/#catalog",
        "itemListElement": []
      },
      {
        "@type": "FAQPage",
        "@id": "https://domain.com/#faq",
        "mainEntity": []
      }
    ]
  }
  ```

### B. Heading & Semantic Integrity
- **Exactly 1 H1:** Never permit 0 or multiple `<h1>` elements.
- **Punctuation Whitespace:** Always include whitespace before/after line breaks (`<br> `) inside headings so screen readers and search bots do not concatenate words.
- **A11y Disclosure Elements:** Never wrap visible disclosure/toggle button labels in `aria-hidden="true"`. Restrict `aria-hidden` strictly to decorative icons.

### C. Image SEO
- 100% modern `.webp` or `.avif` formats.
- 100% explicit `width` and `height` attributes.
- 100% descriptive alt text containing contextual entity and geographic keywords.

---

## 5. Automated Verification Script

Use this headless Python script during audits to certify a live URL:

```python
import urllib.request
import json
import time
from bs4 import BeautifulSoup

def audit_url(url):
    ts_url = f"{url}?qc_check={int(time.time())}"
    req = urllib.request.Request(ts_url, headers={
        'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15'
    })
    with urllib.request.urlopen(req) as resp:
        html = resp.read().decode('utf-8', errors='ignore')

    soup = BeautifulSoup(html, 'html.parser')
    
    # 1. Viewport Check
    vp = soup.find('meta', attrs={'name': 'viewport'})
    print("[1] Viewport Cover:", 'viewport-fit=cover' in (vp['content'] if vp else ''))

    # 2. Hero Preload Alignment
    preloads = [l.get('href') for l in soup.find_all('link') if l.get('rel') == ['preload'] and l.get('as') == 'image']
    hero = soup.find('section', class_=lambda c: c and 'hero' in c) or soup.find(id='hero')
    hero_img = hero.find('img') if hero else None
    print("[2] Hero Preload Match:", hero_img.get('src') in preloads if hero_img else False)

    # 3. External Fonts Elimination
    gfonts = [l for l in soup.find_all('link') if 'fonts.googleapis.com' in (l.get('href') or '')]
    print("[3] External Google Fonts Count:", len(gfonts))

    # 4. Schema Consolidation
    schemas = soup.find_all('script', type='application/ld+json')
    print("[4] Schema Tag Count:", len(schemas))
    if schemas:
        data = json.loads(schemas[0].get_text())
        types = [e.get('@type') for e in data.get('@graph', [])] if '@graph' in data else data.get('@type')
        print("    Entities in @graph:", types)

    # 5. Heading & Alt Checks
    h1s = soup.find_all('h1')
    print("[5] H1 Count:", len(h1s))
    missing_alt = [img for img in soup.find_all('img') if not img.get('alt')]
    print("[6] Images Missing Alt:", len(missing_alt))
```
