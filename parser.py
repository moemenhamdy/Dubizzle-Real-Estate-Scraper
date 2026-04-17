"""
HTML parsing and data extraction logic — v3.0

Updated to match the current Dubizzle website layout:
  - Listings are inside <article> containers (not <li aria-label="Listing">)
  - Uses aria-label selectors where available (Beds, Bathrooms, Area, etc.)
  - Multiple fallback selectors for resilience against class-name changes
  - Uses lxml parser for ~2-3x faster parsing (falls back to html.parser)
"""
from bs4 import BeautifulSoup
import re
import logging
from colorama import Fore

from utils import parse_relative_date, print_warning, print_info

logger = logging.getLogger(__name__)

# Choose the fastest available parser
try:
    import lxml  # noqa: F401
    HTML_PARSER = "lxml"
except ImportError:
    HTML_PARSER = "html.parser"


def _safe_text(element, default="N/A"):
    """Extract text from a BeautifulSoup element safely."""
    if element is None:
        return default
    return element.get_text(strip=True) or default


def _find_by_aria(container, aria_label, tag=None):
    """Find an element by aria-label inside a container."""
    kwargs = {"attrs": {"aria-label": aria_label}}
    if tag:
        return container.find(tag, **kwargs)
    return container.find(**kwargs)


def extract_listings_from_html(html_content: str) -> list[dict]:
    """
    Extract listing data from HTML content.

    Supports the current Dubizzle layout where each listing lives inside
    an <article> element. Falls back to <li aria-label="Listing"> for
    backwards compatibility.

    Args:
        html_content: Raw HTML string.

    Returns:
        List of listing dictionaries.
    """
    soup = BeautifulSoup(html_content, HTML_PARSER)
    listings: list[dict] = []

    # Primary: <article> containers (current layout)
    listing_items = soup.find_all("article")

    # Fallback: legacy <li aria-label="Listing"> containers
    if not listing_items:
        listing_items = soup.find_all("li", attrs={"aria-label": "Listing"})

    print_info(f"Found {len(listing_items)} listings on this page (parser: {HTML_PARSER})")

    for item in listing_items:
        try:
            listing_data = _extract_single_listing(item)
            if listing_data and listing_data.get("url", "N/A") != "N/A":
                listings.append(listing_data)
        except Exception as e:
            print_warning(f"Error extracting listing: {e}")
            logger.debug("Listing extraction error", exc_info=True)
            continue

    return listings


def _extract_single_listing(item) -> dict:
    """
    Extract data from a single listing container.

    Args:
        item: BeautifulSoup Tag for one listing card.

    Returns:
        Dictionary with listing fields.
    """
    data: dict = {}

    # ---- Title ----
    # Try: <div aria-label="Title"> → inner text
    # Fallback: <h2> inside the card
    title_wrapper = _find_by_aria(item, "Title", tag="div")
    if title_wrapper:
        data["title"] = _safe_text(title_wrapper)
    else:
        h2 = item.find("h2")
        data["title"] = _safe_text(h2)

    # ---- Price ----
    # Try: <div aria-label="Price"> → first <span>
    # Fallback: span with class containing "price"
    price_wrapper = _find_by_aria(item, "Price", tag="div")
    if price_wrapper:
        price_span = price_wrapper.find("span")
        price_text = _safe_text(price_span) if price_span else _safe_text(price_wrapper)
    else:
        # Fallback: look for span/div containing "EGP"
        price_elem = item.find(string=re.compile(r"EGP"))
        price_text = price_elem.strip() if price_elem else "N/A"

    price_clean = re.sub(r"[^\d]", "", price_text)
    data["price"] = int(price_clean) if price_clean else 0
    data["price_formatted"] = price_text if price_text != "N/A" else "N/A"

    # ---- Bedrooms ----
    beds_elem = _find_by_aria(item, "Beds")
    if beds_elem:
        # Grab the numeric span inside
        num_span = beds_elem.find("span")
        data["bedrooms"] = _safe_text(num_span) if num_span else _safe_text(beds_elem)
    else:
        data["bedrooms"] = "N/A"

    # ---- Bathrooms ----
    bath_elem = _find_by_aria(item, "Bathrooms")
    if bath_elem:
        num_span = bath_elem.find("span")
        data["bathrooms"] = _safe_text(num_span) if num_span else _safe_text(bath_elem)
    else:
        data["bathrooms"] = "N/A"

    # ---- Area ----
    area_elem = _find_by_aria(item, "Area")
    if area_elem:
        num_span = area_elem.find("span")
        data["area"] = _safe_text(num_span) if num_span else _safe_text(area_elem)
    else:
        data["area"] = "N/A"

    # ---- Location ----
    loc_elem = _find_by_aria(item, "Location")
    if loc_elem:
        location_text = loc_elem.get_text(strip=True).split("•")[0].strip()
        data["location"] = location_text or "N/A"
    else:
        data["location"] = "N/A"

    # ---- Date ----
    date_elem = _find_by_aria(item, "Creation date")
    raw_date = _safe_text(date_elem) if date_elem else "N/A"
    data["posted_date"] = parse_relative_date(raw_date)

    # ---- Company / Agent ----
    data["company"] = _extract_company(item)

    # ---- URL & Listing ID ----
    _extract_url_and_id(item, data)

    return data


def _extract_company(item) -> str:
    """Extract the company/agent name from a listing card."""
    # Look for a dedicated agent/company section
    # Current layout often puts company in a <span> near the bottom
    for candidate_class in ["_8206696c", "e814c74d"]:
        elem = item.find(class_=candidate_class)
        if elem:
            text = elem.get_text(strip=True)
            if text:
                return text

    # Fallback: look for any <span> with a reasonably short text near the bottom
    # that isn't the title, price, or location
    spans = item.find_all("span")
    for span in reversed(spans):  # traverse bottom-up
        text = span.get_text(strip=True)
        # Heuristic: company names are typically 3-50 chars, not numeric, not date-like
        if (
            text
            and 3 <= len(text) <= 50
            and not re.match(r"^\d", text)
            and "ago" not in text.lower()
            and "EGP" not in text
            and "sqm" not in text.lower()
            and "m²" not in text
        ):
            aria = span.get("aria-label", "")
            if aria not in ("Location", "Creation date", "Beds", "Bathrooms", "Area", "Price", "Title"):
                return text

    return "Private"


def _extract_url_and_id(item, data: dict):
    """Extract the listing URL and ID from a listing card."""
    # Find the first <a> with an href pointing to a listing detail page
    for link in item.find_all("a", href=True):
        href = link["href"]
        if "/ad/" in href or "/listing/" in href:
            # Ensure absolute URL
            if href.startswith("/"):
                data["url"] = f"https://www.dubizzle.com.eg{href}"
            else:
                data["url"] = href

            # Extract listing ID — patterns: ID12345.html or /listing/12345/
            id_match = re.search(r"ID(\d+)\.html", href)
            if not id_match:
                id_match = re.search(r"/listing/(\d+)", href)
            if not id_match:
                id_match = re.search(r"-(\d+)\.html", href)

            data["listing_id"] = id_match.group(1) if id_match else "N/A"
            return

    data["url"] = "N/A"
    data["listing_id"] = "N/A"


# ---------------------------------------------------------------------------
# Contact info fetching
# ---------------------------------------------------------------------------

async def fetch_contact_info(page, listing_id: str) -> dict:
    """
    Fetch contact information for a listing using its ID.

    Uses the browser's fetch() to inherit session cookies and headers.

    Args:
        page: Playwright page instance.
        listing_id: Listing ID string.

    Returns:
        Dictionary with contact_name, contact_mobile, contact_whatsapp.
    """
    empty_result = {
        "contact_name": "N/A",
        "contact_mobile": "N/A",
        "contact_whatsapp": "N/A",
    }

    if listing_id == "N/A":
        return empty_result

    try:
        result = await page.evaluate(
            """(listingId) => {
                const url = 'https://www.dubizzle.com.eg/api/listing/' + listingId + '/contactInfo/';
                return fetch(url, {
                    method: 'GET',
                    headers: {
                        'Accept': 'application/json',
                        'X-Requested-With': 'XMLHttpRequest',
                    },
                    credentials: 'include',
                })
                .then(response => {
                    const status = response.status;
                    if (response.ok) {
                        return response.json().then(data => ({success: true, status, data}));
                    }
                    return {success: false, status, data: null};
                })
                .catch(error => ({success: false, status: 0, data: null, error: error.message}));
            }""",
            str(listing_id),
        )

        status = result.get("status", 0)

        if result.get("success") and result.get("data"):
            info = result["data"]
            return {
                "contact_name": info.get("name", "N/A"),
                "contact_mobile": info.get("mobile", "N/A"),
                "contact_whatsapp": info.get("whatsapp", "N/A"),
            }

        if status == 401:
            return {
                "contact_name": "Protected",
                "contact_mobile": "Protected",
                "contact_whatsapp": "Protected",
            }

        return {
            "contact_name": f"Error {status}",
            "contact_mobile": f"Error {status}",
            "contact_whatsapp": f"Error {status}",
        }

    except Exception as e:
        logger.debug(f"Contact fetch error for {listing_id}: {e}")
        return {
            "contact_name": "Error",
            "contact_mobile": "Error",
            "contact_whatsapp": "Error",
        }
