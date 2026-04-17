"""
Dubizzle Real Estate Scraper v3.0
Main entry point for the application
"""
import asyncio
from colorama import init
from rich.console import Console

# Import modules
from cli import (
    get_user_inputs, 
    display_search_summary, 
    display_results_summary, 
    display_top_locations
)
from scraper import DubizzleScraper
from exporter import ExcelExporter
from utils import calculate_statistics, print_error, print_separator

# Initialize
init(autoreset=True)
console = Console()


async def main():
    """Main application entry point"""
    try:
        # Get user inputs through interactive CLI
        PURPOSE, LOCATION, PROPERTY_TYPE, AREA, PRICE, MAX_PAGES = get_user_inputs()
        
        # Prepare search parameters
        search_params = {
            'purpose': PURPOSE,
            'location': LOCATION,
            'property_type': PROPERTY_TYPE,
            'area': AREA,
            'price': PRICE,
            'max_pages': MAX_PAGES
        }
        
        # Display search summary
        display_search_summary(search_params)
        
        # Initialize scraper
        scraper = DubizzleScraper(search_params)
        
        # Perform scraping
        all_listings, pages_scraped = await scraper.scrape()
        
        # Check if we got results
        if not all_listings:
            print_error("No listings found. Please try different search parameters.")
            return
        
        # Calculate statistics
        stats = calculate_statistics(all_listings)
        
        # Export to Excel
        console.print("\n📊 Exporting to Excel...", style="bold cyan")
        exporter = ExcelExporter(all_listings, search_params)
        filename = exporter.export()
        
        # Display results summary
        print_separator()
        display_results_summary(stats, filename, pages_scraped)
        display_top_locations(stats, top_n=5)
        
        console.print("\n✨ Process completed successfully! ✨\n", style="bold green")
        
    except KeyboardInterrupt:
        console.print("\n\n⚠️  Operation cancelled by user", style="bold yellow")
    except Exception as e:
        print_error(f"An error occurred: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
