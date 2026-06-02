# aviasales-search-skill

Hermes Agent skill for searching flights on [Aviasales](https://www.aviasales.ru)
via a stealth Chromium browser (CloakBrowser / chip-relay).

## What it does

Given origin, destination, dates, and passenger count, opens Aviasales,
navigates to the results page, verifies the form reflects the correct pax
count, waits for prices to load, and saves a full-page screenshot.

## Why URL-based, not form-based

Aviasales' SPA form has a known bug where pax count resets to 1 after a
date is selected, and submitting the form sometimes lands on a stale
recent-search URL (e.g. `?params=HEL1`) instead of the `/search/...`
results page.

The script bypasses the form by navigating directly to
`https://www.aviasales.ru/search/{ORIG}{DDMM}{DEST}[{DDMM}]{N}` where N
is the adult passenger count. Aviasales re-renders the form from this
URL with the correct state.

## Install (in a Hermes Agent setup)

```bash
mkdir -p ~/.hermes/skills/aviasales-search
cp -r ./* ~/.hermes/skills/aviasales-search/
```

The skill depends on `chip-relay` (CloakBrowser-backed stealth browser).
Install it first — see [chip-relay skill](https://github.com/nousresearch/hermes-agent).

## Usage

```bash
# Use the Python venv that ships with chip-relay (has playwright preinstalled):
/Users/artem/.local/share/chip-relay/cloakbrowser-venv/bin/python \
  scripts/avi_search.py OUT MOW BJV 25.06.2026 02.07.2026 2 --direct

# Return flight:
/Users/artem/.local/share/chip-relay/cloakbrowser-venv/bin/python \
  scripts/avi_search.py RET BJV MOW 02.07.2026 09.07.2026 2 --direct
```

Arguments:
1. `label` — short tag for filename and console output (`OUT`, `RET`, etc).
2. `origin` — IATA code (`MOW`).
3. `dest` — IATA code (`BJV`).
4. `dep` — departure date in `DD.MM.YYYY`.
5. `ret` — return date in `DD.MM.YYYY` (omit for one-way; pass empty string).
6. `adults` — integer.

Flags:
- `--direct` — try to apply the "Прямые рейсы" filter (best-effort; falls
  back gracefully if the link is not found).

## Output

- Screenshot to `/tmp/avi_{label}_{ORIG}_{DEST}.png` (full page).
- Console output: URL, pax count, total price lines, top 10 unique prices.

## Verification

The script self-checks before saving:
- The form's `[data-test-id="passenger-numbers"]` shows the requested N
  (e.g. `"2 пассажира"`).
- At least 3 price lines (`\d[\d\s\u202f\xa0]*\s*₽`) in the body text.

If either fails, no screenshot is saved and a warning is printed.

## Known issues

- The "Только прямые" filter on the results page is rendered as a link
  with overlapping text — a naive `a:has-text("Прямые рейсы")` selector
  often clicks the wrong element. When the filter can't be applied, the
  script prints a warning and continues with unfiltered results.
  Visual filter the screenshot, or fix the selector.
- Bypass idea: navigate to
  `https://www.aviasales.ru/search/.../direct` (not yet tested).

## Files

- `SKILL.md` — the skill manifest (for Hermes Agent).
- `scripts/avi_search.py` — main script.
- `references/iata_codes.md` — common IATA codes for CIS origins and
  popular destinations.

## License

MIT.
