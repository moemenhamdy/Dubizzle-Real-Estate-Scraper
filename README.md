<p align="center">
  <h1 align="center">🏠 Dubizzle Real Estate Scraper</h1>
  <p align="center">
    <strong>Advanced property data extraction tool for Dubizzle Egypt</strong>
  </p>
  <p align="center">
    <img src="https://img.shields.io/badge/version-3.0-blue?style=flat-square" alt="Version">
    <img src="https://img.shields.io/badge/python-3.10+-green?style=flat-square&logo=python&logoColor=white" alt="Python">
    <img src="https://img.shields.io/badge/playwright-automation-orange?style=flat-square&logo=playwright" alt="Playwright">
    <img src="https://img.shields.io/badge/license-MIT-lightgrey?style=flat-square" alt="License">
  </p>
</p>

---

A powerful, modular scraping tool that automates property search on [Dubizzle Egypt](https://www.dubizzle.com.eg) and exports comprehensive real estate data — including pricing, specs, location, and agent contact info — into beautifully formatted Excel reports.

## ✨ Key Features

| Feature | Description |
|---------|-------------|
| 🔍 **Smart Search** | Configure purpose, location, property type, area & price filters through an interactive CLI |
| 📍 **Live Location Autocomplete** | Type a location and get real-time suggestions from Dubizzle's API — just like the website |
| 📄 **Multi-Page Scraping** | Automatically paginate through up to 50 pages of search results |
| 📞 **Contact Extraction** | Fetch agent names, phone numbers & WhatsApp from Dubizzle's API |
| ⚡ **Concurrent Fetching** | Parallel contact info requests (5x faster than sequential) |
| 🔄 **Auto-Retry** | Exponential backoff retries for transient network/timeout failures |
| 🛡️ **Anti-Detection** | Stealth browser automation with fingerprint spoofing |
| 📊 **Rich Excel Reports** | Multi-sheet workbooks with statistics, formatting, and clickable links |
| 💾 **Save/Load Configs** | Persist your search parameters for repeated use |
| 🎨 **Beautiful CLI** | Rich terminal output with progress bars, tables, and color coding |

## 📐 Architecture

```
┌─────────┐     ┌──────────┐     ┌──────────┐     ┌──────────┐
│ main.py │────▶│  cli.py  │────▶│scraper.py│────▶│parser.py │
│ (entry) │     │ (prompts)│     │(browser) │     │(extract) │
└─────────┘     └──────────┘     └──────────┘     └──────────┘
     │                                                  │
     │                                                  ▼
     │          ┌──────────┐     ┌──────────┐     ┌──────────┐
     └─────────▶│exporter  │◀────│ utils.py │◀────│config.py │
                │  (.xlsx) │     │(helpers) │     │(settings)│
                └──────────┘     └──────────┘     └──────────┘
```

## 📁 Project Structure

```
Dubizzle/
├── main.py              # Application entry point & orchestration
├── config.py            # All constants, selectors, timeouts, styling
├── cli.py               # Interactive CLI menus, banners, result display
├── scraper.py           # Playwright browser automation & page navigation
├── parser.py            # BeautifulSoup HTML parsing & data extraction
├── location_search.py   # Live location autocomplete via Dubizzle's API
├── exporter.py          # Excel workbook generation with rich formatting
├── utils.py             # Date parsing, statistics, config persistence
├── requirements.txt     # Python dependencies
├── saved_searches/      # Saved search configurations (JSON)
└── .gitignore
```

## 🚀 Installation

### Prerequisites

- **Python 3.10+** — [Download](https://www.python.org/downloads/)
- **pip** — Comes with Python

### Step 1 — Clone the Repository

```bash
git clone https://github.com/yourusername/dubizzle-scraper.git
cd dubizzle-scraper
```

### Step 2 — Create a Virtual Environment (Recommended)

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3 — Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Install Playwright Browser

```bash
playwright install chromium
```

> **Note:** This downloads a Chromium binary (~150 MB). It only needs to run once.

## 📖 Usage

### Quick Start

```bash
python main.py
```

The interactive CLI will guide you through:

1. **Property Purpose** — Sale or Rent
2. **Location** — Type to search, then **select from live suggestions** fetched from Dubizzle's API (with full hierarchical paths like `Egypt > Cairo > Maadi`)
3. **Property Type** — Apartments, Villas, Vacation Homes, Commercial, Buildings & Lands
4. **Area Range** *(optional)* — Minimum and maximum area in sqm
5. **Price Range** *(optional)* — Minimum and maximum price in EGP
6. **Pages to Scrape** — 1 to 50 pages
7. **Save Configuration** *(optional)* — Save for future reuse

### Loading a Saved Configuration

If you have previously saved search configurations, the tool will offer to load them at startup.

### Example Session

```
⚙️  Configuring search filters...
✓ Selected purpose: Sale
✓ Selected location: New Cairo
✓ Selected property type: Apartment
✓ Set price range: EGP 1,000,000 - 5,000,000

🔍 Executing search...

📄 Page 1/5
  ✓ Extracted 20 listings from page 1
  📈 Running total: 20 listings

📄 Page 2/5
  ✓ Extracted 20 listings from page 2
  📈 Running total: 40 listings

...

✅ Scraping complete! 100 listings across 5 pages

📞 Fetching contact information...
  📞 Contacts fetched: 100/100

✓ Data exported to: dubizzle_listings_20260418_001430.xlsx
```

## 📊 Excel Output

The generated Excel workbook contains two sheets:

### 📋 Summary & Stats Sheet

| Section | Content |
|---------|---------|
| Search Parameters | Purpose, location, property type, filters used |
| Results Statistics | Total listings, average price, median price, price range |
| Area Statistics | Average area in sqm |
| Top 10 Locations | Location breakdown by listing count |

### 🏠 Property Listings Sheet

| Column | Description |
|--------|-------------|
| # | Row number |
| Title | Property listing title |
| Price (EGP) | Price with number formatting |
| Beds | Number of bedrooms |
| Baths | Number of bathrooms |
| Area (sqm) | Property area |
| Location | Property location |
| Listed Date | When the listing was posted |
| Company / Agent | Real estate company or "Private" |
| Contact Name | Agent name (if available) |
| Phone | Phone number (if available) |
| Listing URL | Clickable link to the original listing |

**Features:** alternating row colors, frozen headers, auto-filters, hyperlinks, and number formatting.

## ⚙️ Configuration Reference

All settings are in [`config.py`](config.py):

| Setting | Default | Description |
|---------|---------|-------------|
| `PAGE_LOAD_TIMEOUT` | `60000` ms | Max time to wait for page load |
| `SELECTOR_TIMEOUT` | `15000` ms | Max time to wait for elements |
| `NAVIGATION_DELAY` | `2000` ms | Delay after navigation events |
| `PAGINATION_DELAY` | `2000` ms | Delay between page navigations |
| `CONTACT_INFO_DELAY` | `200` ms | Delay between contact API calls |
| `CONTACT_FETCH_CONCURRENCY` | `5` | Parallel contact fetch workers |
| `MAX_RETRIES` | `3` | Retry attempts for failed operations |
| `RETRY_BACKOFF` | `2` s | Exponential backoff base |
| `DEFAULT_MAX_PAGES` | `5` | Default pages to scrape |
| `MAX_PAGE_LIMIT` | `50` | Maximum pages allowed |

### Browser Settings

The scraper uses a Chromium browser with anti-detection measures:

- Custom User-Agent (Chrome 131)
- WebDriver flag removal
- Chrome runtime spoofing
- Permissions query override
- Canvas fingerprint protection
- Realistic locale and timezone (`en-US`, `Africa/Cairo`)

## 🛡️ Anti-Detection

The scraper employs multiple stealth techniques to avoid bot detection:

1. **WebDriver flag** — Removed from `navigator` object
2. **Chrome runtime** — Spoofed `window.chrome` object
3. **Plugins** — Fake plugin array
4. **Languages** — Realistic language preferences
5. **Permissions** — Override notifications permission query
6. **Canvas** — Protected against fingerprinting
7. **User-Agent** — Modern Chrome on Windows 10

## 🐛 Troubleshooting

### Browser doesn't launch

```bash
# Reinstall the browser binary
playwright install chromium
```

### `lxml` installation fails

The scraper falls back to Python's built-in `html.parser` automatically. You can also install lxml separately:

```bash
# Windows
pip install lxml

# macOS (may need Xcode tools)
xcode-select --install
pip install lxml

# Linux (Debian/Ubuntu)
sudo apt-get install libxml2-dev libxslt-dev
pip install lxml
```

### Contact info shows "Protected"

This is expected for some listings. Dubizzle requires authentication to view certain contact details. The scraper will show "Protected" for these entries.

### Contact info shows "Error 429"

You're being rate-limited. Increase `CONTACT_INFO_DELAY` in `config.py` (e.g., to `500` ms) and decrease `CONTACT_FETCH_CONCURRENCY` (e.g., to `2`).

### Selectors not finding elements

The website may have been updated. Check the [Dubizzle real estate page](https://www.dubizzle.com.eg/en/realestate/) and update the selectors in `parser.py`. The parser uses `aria-label` attributes where possible for resilience.

### Import errors

```bash
# Make sure all dependencies are installed
pip install -r requirements.txt
```

## 📝 Changelog

### v3.0 (Current)

- ⚡ **URL-based pagination** — Direct URL navigation instead of fragile button clicking
- ⚡ **Concurrent contact fetching** — 5x faster with parallel API requests
- 🔄 **Retry with exponential backoff** — Automatic recovery from transient failures
- 🛡️ **Enhanced stealth** — Chrome runtime, permissions, and canvas spoofing
- 🔧 **Updated selectors** — Matches the latest Dubizzle website layout
- 📦 **lxml parser** — ~2-3x faster HTML parsing (with automatic fallback)
- 🐛 **Proper error handling** — Typed exceptions instead of bare `except:`
- 📖 **Comprehensive README** — Full documentation with troubleshooting

### v2.0

- Modular architecture (7 modules)
- Rich CLI interface
- Enhanced Excel export with statistics
- Search configuration save/load
- Anti-detection measures

### v1.0

- Initial monolithic scraper

## 📄 License

This project is provided for **educational and personal use only**. Please respect [Dubizzle's Terms of Service](https://www.dubizzle.com.eg/en/terms/).

## ⚠️ Disclaimer

This tool is intended for educational purposes and personal research. The authors are not responsible for any misuse. Please:

- **Respect rate limits** — Don't overwhelm the server with requests
- **Follow ToS** — Comply with Dubizzle's terms of service
- **Use responsibly** — Only scrape data you have a legitimate need for
- **Be considerate** — Add reasonable delays between requests

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request
