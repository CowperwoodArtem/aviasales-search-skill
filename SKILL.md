---
name: aviasales-search
description: Search flights on Aviasales (aviasales.ru) via a stealth Chromium browser (CloakBrowser / chip-relay). Use when the user needs flight prices, dates, or comparison between Moscow/other-origin → Bodrum/any-dest with specific passenger counts and dates. Uses the URL-based search route (`/search/ORIGDDMMDESTDDMMN`) to bypass the SPA's flaky form (which often resets pax to 1 and falls back to recent searches).
---

# Aviasales search via chip-relay

Searches flights on aviasales.ru using a CloakBrowser-backed CDP browser and
captures a screenshot of the results. Designed to work around Aviasales' SPA
form, which has a known bug where pax count resets to 1 after date input.

## Why URL-based and not form-based

Aviasales' SPA form is unreliable for automation:
- The pax form resets to 1 after a date is selected.
- Submitting the form often navigates to a wrong URL like
  `https://www.aviasales.ru/?params=HEL1` (an old recent search) instead of
  the `/search/...` results page.
- The "Только прямые" filter on the results page is rendered as a link
  whose text overlaps with a separate "Прямые рейсы" label, so a naive
  `text=` selector clicks the wrong element.

Instead, navigate directly to
`https://www.aviasales.ru/search/{ORIG}{DDMM}{DEST}[{DDMM}]{N}` where N is
the number of adult passengers. Aviasales re-renders the form from this
URL and shows the correct pax count and results.

## Prerequisites

- `chip-relay` skill installed (CloakBrowser at `http://127.0.0.1:18800`).
  See `~/.hermes/skills/chip-relay/SKILL.md` for setup.
- Python 3.9+ with the playwright wheel from chip-relay's venv:
  `/Users/artem/.local/share/chip-relay/cloakbrowser-venv/bin/python`.

## Usage

```
# From chip-relay's venv (has playwright preinstalled):
/Users/artem/.local/share/chip-relay/cloakbrowser-venv/bin/python \
  scripts/avi_search.py OUT MOW BJV 25.06.2026 02.07.2026 2 --direct

# Same for return:
/Users/artem/.local/share/chip-relay/cloakbrowser-venv/bin/python \
  scripts/avi_search.py RET BJV MOW 02.07.2026 09.07.2026 2 --direct
```

Arguments:
1. `label` — short tag used in screenshot filename and console output (e.g. `OUT`, `RET`).
2. `origin` — IATA code (e.g. `MOW`).
3. `dest` — IATA code (e.g. `BJV`).
4. `dep` — departure date in `DD.MM.YYYY`.
5. `ret` — return date in `DD.MM.YYYY` (omit for one-way; pass empty string).
6. `adults` — integer, number of adult passengers.

Flags:
- `--direct` — try to apply the "Прямые рейсы" filter on the results page.
  Best-effort: if the link isn't found, results are unfiltered.

## Output

- Screenshot to `/tmp/avi_{label}_{ORIG}_{DEST}.png` (full page).
- Console output: URL, pax count, total price lines, top 10 unique prices.

## Verification checklist

The script self-verifies before saving the screenshot:
- `[data-test-id="passenger-numbers"]` element on the results page shows the
  requested N (e.g. "2 пассажира").
- At least 3 price lines (`\d[\d\s\u202f\xa0]*\s*₽`) in the body.

If either fails, no screenshot is saved and a warning is printed.

## Known issues

- The "Только прямые" filter is not reliably clickable. The DOM
  `a:has-text("Прямые рейсы")` selector often matches the wrong link
  (a help-tooltip or the page heading). When the filter can't be applied,
  the script prints a warning and continues with unfiltered results.
- Bypass for now: visually filter the screenshot. Or use the URL
  `https://www.aviasales.ru/search/.../direct` (not yet tested).
- Aviasales encodes pax count as the last digit of the search URL path.
  e.g. `MOW2506BJV02072` → MOW→BJV, 25.06→02.07, **2 adults**.

## Files

- `scripts/avi_search.py` — main script.
- `references/iata_codes.md` — common Russian/CIS origin IATA codes.

## Environment

- CDP endpoint: `http://127.0.0.1:18800` (set by chip-relay).
- Browser: CloakBrowser (stealth Chromium with Windows-Chrome fingerprint).
