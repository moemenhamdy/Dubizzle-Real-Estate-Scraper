"""
Web scraping and browser automation logic — v3.0

Key improvements over v2.0:
  - URL-based pagination (no fragile "Next" button clicking)
  - Concurrent contact info fetching via asyncio.Semaphore
  - Retry logic with exponential backoff for transient failures
  - Updated selectors matching the latest Dubizzle layout
  - Enhanced stealth and anti-detection
  - Typed exception handling (no bare except)
"""
import asyncio
import logging
from urllib.parse import urljoin, urlparse, parse_qs, urlencode, urlunparse
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
from rich.console import Console
from rich.progress import track

from config import (
    BASE_URL, BROWSER_ARGS, USER_AGENT, VIEWPORT_SIZE, STEALTH_SCRIPT,
    PAGE_LOAD_TIMEOUT, SELECTOR_TIMEOUT, NAVIGATION_DELAY,
    PAGINATION_DELAY, CONTACT_INFO_DELAY,
    CONTACT_FETCH_CONCURRENCY, MAX_RETRIES, RETRY_BACKOFF,
)
from parser import extract_listings_from_html, fetch_contact_info
from utils import print_success, print_warning, print_info, print_error

console = Console()
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Retry helper
# ---------------------------------------------------------------------------

async def retry_async(coro_func, *args, retries=MAX_RETRIES, backoff=RETRY_BACKOFF, description="operation"):
    """
    Retry an async callable with exponential backoff.

    Args:
        coro_func: An async callable (not a coroutine itself).
        *args: Arguments forwarded to the callable.
        retries: Maximum number of attempts.
        backoff: Base delay in seconds (doubles each retry).
        description: Human-readable label for log messages.

    Returns:
        The return value of the callable on success.

    Raises:
        The last exception if all retries are exhausted.
    """
    last_exc = None
    for attempt in range(1, retries + 1):
        try:
            return await coro_func(*args)
        except (PlaywrightTimeout, Exception) as exc:
            last_exc = exc
            if attempt < retries:
                delay = backoff ** attempt
                print_warning(f"{description} failed (attempt {attempt}/{retries}): {exc} — retrying in {delay}s")
                await asyncio.sleep(delay)
            else:
                print_error(f"{description} failed after {retries} attempts: {exc}")
    raise last_exc  # type: ignore[misc]


# ---------------------------------------------------------------------------
# Main scraper class
# ---------------------------------------------------------------------------

class DubizzleScraper:
    """Main scraper class for Dubizzle real estate listings"""

    def __init__(self, search_params: dict):
        """
        Initialize scraper with search parameters.

        Args:
            search_params: Search configuration dictionary with keys:
                purpose, location, property_type, area, price, max_pages
        """
        self.purpose: int = search_params['purpose']
        self.location: str = search_params['location']
        self.property_type: int = search_params['property_type']
        self.area = search_params.get('area')
        self.price = search_params.get('price')
        self.max_pages: int = search_params.get('max_pages', 5)
        self.all_listings: list[dict] = []
        self._results_url: str | None = None  # stored after first search

    # ----- browser setup -----

    async def setup_browser(self, playwright):
        """
        Launch browser with anti-detection measures.

        Returns:
            tuple: (browser, context, page)
        """
        console.print("🚀 Launching browser...", style="bold cyan")

        browser = await playwright.chromium.launch(
            headless=False,
            args=BROWSER_ARGS,
            ignore_default_args=["--enable-automation"],
        )

        context = await browser.new_context(
            viewport=VIEWPORT_SIZE,
            user_agent=USER_AGENT,
            ignore_https_errors=True,
            java_script_enabled=True,
            locale="en-US",
            timezone_id="Africa/Cairo",
            has_touch=False,
            is_mobile=False,
        )

        # Inject stealth before every page navigation
        await context.add_init_script(STEALTH_SCRIPT)

        page = await context.new_page()
        return browser, context, page

    # ----- navigation -----

    async def navigate_to_search(self, page):
        """Navigate to the real-estate search page and wait for the form."""
        url = f"{BASE_URL}/en/realestate/"
        console.print(f"🌐 Navigating to {url}", style="cyan")
        await page.goto(url, timeout=PAGE_LOAD_TIMEOUT, wait_until="domcontentloaded")
        # Wait until the search form is interactive
        await page.wait_for_selector("#purpose", timeout=SELECTOR_TIMEOUT)

    # ----- search filters -----

    async def configure_search_filters(self, page):
        """Configure all search filters through the UI."""
        console.print("\n⚙️  Configuring search filters...", style="bold yellow")

        # --- Purpose (Sale / Rent) ---
        purpose_text = "Sale" if self.purpose == 0 else "Rent"
        await page.click("#purpose")
        await asyncio.sleep(0.5)
        await page.click(f"[aria-label='Filterable dropdown'] div:nth-child({self.purpose + 1})")
        print_success(f"Selected purpose: {purpose_text}")

        # --- Location ---
        await page.fill("[placeholder='Location or Compound']", self.location + " ")
        await asyncio.sleep(NAVIGATION_DELAY / 1000)
        await asyncio.sleep(2)  # allow dropdown to populate
        try:
            await page.wait_for_selector("[aria-label='Locations dropdown'] div:nth-child(2)", timeout=5000)
            await page.click("[aria-label='Locations dropdown'] div:nth-child(2)")
        except PlaywrightTimeout:
            # Fallback: press Enter to accept first suggestion
            await page.keyboard.press("Enter")
        print_success(f"Selected location: {self.location}")

        # --- Property Type ---
        property_type_names = ["Apartment", "Villa", "Vacation Home", "Commercial", "Building & Land"]
        await page.click("#selectedCategory")
        await asyncio.sleep(0.5)
        await page.click(f"[aria-label='Filterable dropdown'] div:nth-child({self.property_type + 1})")
        print_success(f"Selected property type: {property_type_names[self.property_type]}")

        # --- Area filter ---
        if self.area and self.area != (0, None):
            try:
                await page.click("[aria-label='Area']")
                await asyncio.sleep(0.5)
                area_inputs = await page.query_selector_all("#inactiveNumericInput")
                if len(area_inputs) >= 2:
                    await area_inputs[0].fill(f"{self.area[0]}")
                    if self.area[1]:
                        await area_inputs[1].fill(f"{self.area[1]}")
                    await page.click("text=Apply")
                    area_text = f"{self.area[0]} - {self.area[1] if self.area[1] else 'Any'} sqm"
                    print_success(f"Set area range: {area_text}")
            except Exception as e:
                print_warning(f"Could not set area filter: {e}")

        # --- Price filter ---
        if self.price and self.price != (0, None):
            try:
                await page.click("[aria-label='Price']")
                await asyncio.sleep(0.5)
                price_inputs = await page.query_selector_all("#inactiveNumericInput")
                if len(price_inputs) >= 2:
                    await price_inputs[0].fill(f"{self.price[0]}")
                    if self.price[1]:
                        await price_inputs[1].fill(f"{self.price[1]}")
                    await page.click("text=Apply")
                    price_text = (
                        f"EGP {self.price[0]:,} - {self.price[1]:,}"
                        if self.price[1]
                        else f"EGP {self.price[0]:,}+"
                    )
                    print_success(f"Set price range: {price_text}")
            except Exception as e:
                print_warning(f"Could not set price filter: {e}")

        await asyncio.sleep(1)

    # ----- execute search -----

    async def execute_search(self, page):
        """Click the search / Find button and store the results URL."""
        console.print("\n🔍 Executing search...", style="bold cyan")

        # Use a robust selector — the red "Find" button
        find_button = await page.query_selector("button:has-text('Find')")
        if not find_button:
            find_button = await page.query_selector("button[type='submit']")
        if not find_button:
            # Last resort: evaluate a broad search
            find_button = await page.query_selector("form button")

        if find_button:
            await find_button.click()
        else:
            print_warning("Could not find the search button — attempting form submit")
            await page.evaluate("document.querySelector('form')?.submit()")

        await page.wait_for_load_state("domcontentloaded")
        await asyncio.sleep(NAVIGATION_DELAY / 1000)

        # Dismiss any overlay / popup
        await self._dismiss_overlays(page)

        # Store the results base URL for pagination
        self._results_url = page.url
        console.print(f"📎 Results URL: {self._results_url}", style="dim")

    # ----- overlay dismissal -----

    @staticmethod
    async def _dismiss_overlays(page):
        """Remove fixed/absolute overlays that block interaction."""
        try:
            await page.evaluate("""
                document.querySelectorAll('[class*="overlay"], [class*="modal"], [class*="popup"]')
                    .forEach(el => {
                        const style = window.getComputedStyle(el);
                        if (style.position === 'fixed' || style.position === 'absolute') {
                            el.remove();
                        }
                    });
            """)
        except Exception:
            pass  # overlays may not exist

    # ----- URL-based pagination -----

    def _build_page_url(self, page_num: int) -> str:
        """
        Build the URL for a specific results page number.

        Uses the stored results URL and sets/replaces the `page` query parameter.
        """
        if not self._results_url:
            raise RuntimeError("Results URL not captured yet — run execute_search first")

        parsed = urlparse(self._results_url)
        params = parse_qs(parsed.query)
        params['page'] = [str(page_num)]
        new_query = urlencode(params, doseq=True)
        return urlunparse(parsed._replace(query=new_query))

    # ----- page scraping -----

    async def _scrape_single_page(self, page, page_num: int) -> list[dict]:
        """
        Scrape a single page of listings.

        Args:
            page: Playwright page instance
            page_num: Current page number

        Returns:
            List of listing dicts from this page (may be empty).
        """
        try:
            await page.wait_for_selector("article", timeout=SELECTOR_TIMEOUT)
        except PlaywrightTimeout:
            print_warning(f"No listings found on page {page_num} (timeout)")
            return []

        # Small extra wait to ensure lazy-loaded content settles
        await asyncio.sleep(1)

        content = await page.content()
        listings = extract_listings_from_html(content)

        console.print(f"  ✓ Extracted {len(listings)} listings from page {page_num}", style="green")
        return listings

    async def scrape_page(self, page, page_num: int) -> list[dict]:
        """Scrape a page with retry logic."""
        return await retry_async(
            self._scrape_single_page, page, page_num,
            description=f"Page {page_num} scrape",
        )

    # ----- navigate to page -----

    async def navigate_to_page(self, page, page_num: int) -> bool:
        """
        Navigate to a specific results page via URL.

        Returns:
            True if navigation succeeded and listings are present.
        """
        target_url = self._build_page_url(page_num)
        console.print(f"  ⏭️  Navigating to page {page_num}...", style="cyan")

        try:
            await page.goto(target_url, timeout=PAGE_LOAD_TIMEOUT, wait_until="domcontentloaded")
            await asyncio.sleep(PAGINATION_DELAY / 1000)
            await self._dismiss_overlays(page)

            # Verify listings are present
            try:
                await page.wait_for_selector("article", timeout=SELECTOR_TIMEOUT)
                return True
            except PlaywrightTimeout:
                print_warning(f"No listings on page {page_num} — likely past last page")
                return False

        except Exception as e:
            print_warning(f"Navigation to page {page_num} failed: {e}")
            return False

    # ----- concurrent contact info -----

    async def fetch_all_contact_info(self, page):
        """
        Fetch contact information for all listings using bounded concurrency.
        """
        if not self.all_listings:
            return

        console.print("\n📞 Fetching contact information...", style="bold cyan")

        semaphore = asyncio.Semaphore(CONTACT_FETCH_CONCURRENCY)

        async def _fetch_one(listing: dict):
            async with semaphore:
                listing_id = listing.get('listing_id', 'N/A')
                contact_info = await fetch_contact_info(page, listing_id)
                listing.update(contact_info)
                await asyncio.sleep(CONTACT_INFO_DELAY / 1000)

        # Fire all tasks concurrently (bounded by semaphore)
        tasks = [asyncio.create_task(_fetch_one(lst)) for lst in self.all_listings]

        # Track progress
        completed = 0
        total = len(tasks)
        for coro in asyncio.as_completed(tasks):
            await coro
            completed += 1
            if completed % 10 == 0 or completed == total:
                console.print(f"  📞 Contacts fetched: {completed}/{total}", style="dim cyan")

        print_success(f"Contact information fetched for all {total} listings!")

    # ----- main entry -----

    async def scrape(self) -> tuple[list[dict], int]:
        """
        Main scraping entry point.

        Returns:
            (all_listings, pages_scraped)
        """
        async with async_playwright() as playwright:
            browser, context, page = await self.setup_browser(playwright)

            try:
                # Step 1 — navigate & configure
                await self.navigate_to_search(page)
                await self.configure_search_filters(page)
                await self.execute_search(page)

                console.print("\n📊 Starting data extraction...", style="bold yellow")

                # Step 2 — scrape page 1 (already on it)
                pages_scraped = 0
                page_num = 1

                listings = await self.scrape_page(page, page_num)
                self.all_listings.extend(listings)
                pages_scraped = 1
                console.print(f"  📈 Running total: {len(self.all_listings)} listings", style="yellow")

                # Step 3 — scrape remaining pages via URL navigation
                for page_num in range(2, self.max_pages + 1):
                    console.print(f"\n📄 Page {page_num}/{self.max_pages}", style="bold blue")

                    success = await self.navigate_to_page(page, page_num)
                    if not success:
                        console.print("  ⛔ No more pages available", style="yellow")
                        break

                    listings = await self.scrape_page(page, page_num)
                    if not listings:
                        console.print("  ⛔ Empty page — stopping", style="yellow")
                        break

                    self.all_listings.extend(listings)
                    pages_scraped = page_num
                    console.print(f"  📈 Running total: {len(self.all_listings)} listings", style="yellow")

                console.print(
                    f"\n✅ Scraping complete! {len(self.all_listings)} listings across {pages_scraped} pages",
                    style="bold green",
                )

                # Step 4 — fetch contacts concurrently
                await self.fetch_all_contact_info(page)

            finally:
                console.print("\n🔒 Closing browser...", style="cyan")
                await browser.close()

            return self.all_listings, pages_scraped
