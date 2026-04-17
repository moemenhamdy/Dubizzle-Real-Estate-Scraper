"""
Configuration constants and settings for Dubizzle scraper
"""

# Application Settings
APP_NAME = "Dubizzle Real Estate Scraper"
APP_VERSION = "3.0"
BASE_URL = "https://www.dubizzle.com.eg"

# Search Options
PURPOSE_OPTIONS = ["Sale", "Rent"]
PROPERTY_TYPE_OPTIONS = [
    "Apartments",
    "Villas",
    "Vacation Homes",
    "Commercial",
    "Buildings & Lands"
]

# Browser Settings
BROWSER_ARGS = [
    '--disable-blink-features=AutomationControlled',
    '--start-maximized',
    '--no-sandbox',
    '--disable-setuid-sandbox',
    '--disable-infobars',
    '--disable-dev-shm-usage',
    '--disable-gpu',
    '--window-position=0,0',
    '--ignore-certificate-errors',
    '--ignore-certificate-errors-spki-list',
]

USER_AGENT = (
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
    'AppleWebKit/537.36 (KHTML, like Gecko) '
    'Chrome/131.0.0.0 Safari/537.36'
)

VIEWPORT_SIZE = {'width': 1920, 'height': 1080}

# Stealth Script to avoid bot detection
STEALTH_SCRIPT = """
    // Hide webdriver flag
    Object.defineProperty(navigator, 'webdriver', {
        get: () => undefined
    });

    // Fake plugins array
    Object.defineProperty(navigator, 'plugins', {
        get: () => [1, 2, 3, 4, 5],
    });

    // Set realistic languages
    Object.defineProperty(navigator, 'languages', {
        get: () => ['en-US', 'en', 'ar'],
    });

    // Remove webdriver from prototype
    const newProto = navigator.__proto__;
    delete newProto.webdriver;
    navigator.__proto__ = newProto;

    // Fake chrome runtime
    window.chrome = {
        runtime: {},
        loadTimes: function() {},
        csi: function() {},
        app: {}
    };

    // Override permissions query
    const originalQuery = window.navigator.permissions.query;
    window.navigator.permissions.query = (parameters) =>
        parameters.name === 'notifications'
            ? Promise.resolve({ state: Notification.permission })
            : originalQuery(parameters);

    // Spoof canvas fingerprint slightly
    const toBlob = HTMLCanvasElement.prototype.toBlob;
    const toDataURL = HTMLCanvasElement.prototype.toDataURL;
    const getImageData = CanvasRenderingContext2D.prototype.getImageData;

    HTMLCanvasElement.prototype.toBlob = function(...args) {
        return toBlob.apply(this, args);
    };
    HTMLCanvasElement.prototype.toDataURL = function(...args) {
        return toDataURL.apply(this, args);
    };
    CanvasRenderingContext2D.prototype.getImageData = function(...args) {
        return getImageData.apply(this, args);
    };
"""

# Timeouts (in milliseconds)
PAGE_LOAD_TIMEOUT = 60000
SELECTOR_TIMEOUT = 15000
NAVIGATION_DELAY = 2000
PAGINATION_DELAY = 2000
CONTACT_INFO_DELAY = 200  # ms between contact info requests per worker

# Concurrency & Retry Settings
CONTACT_FETCH_CONCURRENCY = 5  # parallel contact info requests
MAX_RETRIES = 3
RETRY_BACKOFF = 2  # exponential backoff base in seconds

# Excel Color Palette
EXCEL_COLORS = {
    'DARK_BLUE': '1B2A4A',
    'MED_BLUE': '2E5090',
    'LIGHT_BLUE': 'D6E4F0',
    'ACCENT_BLUE': '4472C4',
    'ROYAL_BLUE': '2E75B6',
    'GREEN': '1B7A3D',
    'ROW_ALT_1': 'F7F9FC',
    'ROW_ALT_2': 'FFFFFF',
    'BORDER_COLOR': 'B4C6E7',
    'GREY': '666666',
    'TEXT_DARK': '333333',
}

# Excel Column Configuration
EXCEL_HEADERS = [
    '#', 'Title', 'Price (EGP)', 'Beds', 'Baths', 'Area (sqm)', 
    'Location', 'Listed Date', 'Company / Agent', 'Contact Name', 'Phone', 'Listing URL'
]

EXCEL_COLUMN_WIDTHS = {
    'A': 6,    # #
    'B': 80,   # Title
    'C': 16,   # Price
    'D': 8,    # Beds
    'E': 8,    # Baths
    'F': 13,   # Area
    'G': 30,   # Location
    'H': 14,   # Date
    'I': 28,   # Company
    'J': 22,   # Contact Name
    'K': 18,   # Phone
    'L': 15    # URL
}

# Row Heights
EXCEL_HEADER_HEIGHT = 35
EXCEL_DATA_ROW_HEIGHT = 30

# API Endpoints
CONTACT_INFO_API = f"{BASE_URL}/api/listing/{{listing_id}}/contactInfo/"

# Default Values
DEFAULT_MAX_PAGES = 5
MAX_PAGE_LIMIT = 50
MIN_PAGE_LIMIT = 1
