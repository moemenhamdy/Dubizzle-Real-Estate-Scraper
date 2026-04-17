"""
CLI interface and user input handling
"""
from colorama import init, Fore, Style, Back
import inquirer
from inquirer.themes import GreenPassion
import os
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn, TimeRemainingColumn
from rich.panel import Panel
from rich import box

from config import PURPOSE_OPTIONS, PROPERTY_TYPE_OPTIONS, DEFAULT_MAX_PAGES, MAX_PAGE_LIMIT
from utils import list_saved_configs, load_search_config, print_separator, format_price

# Initialize colorama and console
init(autoreset=True)
console = Console()


def clear_screen():
    """Clear the terminal screen"""
    os.system('cls' if os.name == 'nt' else 'clear')


def display_banner():
    """Display a colorful welcome banner"""
    clear_screen()

    ascii_art = """                                                                                                                                                                             
                                                  +                                                 
                                                 *%:.                                               
                                               +%%-*%                                               
                                              %%-+%%%                                               
               .                   .         -%.%%%%%.                                              
             @@@.                @@@.         +**  *%%                         @@@                  
             @@@.                @@@.           %@@%-#                         @@@                  
             @@@.                @@@:            ::                            @@@                  
      @@@@@@@@@@.  @@@     =@@#  @@@@@@@@@@=   *@@@@*  #@@@@@@@@#  @@@@@@@@@:  @@@   :@@@@@@@@      
     @@@-    @@@.  @@@     =@@#  @@@-    @@@#  *@@@@*       *@@%        @@@=   @@@  *@@#    @@@.    
    *@@+     @@@.  @@@     =@@#  @@@.     @@@  +@@@@=      @@@:        @@@     @@@  @@@-::::*@@#    
    %@@-     @@@.  @@@     =@@#  @@@.     @@@.  @@@@     .@@@        -@@#      @@@ :@@@@@@@@@@@%    
    =@@@     @@@.  @@@     *@@+  @@@.    .@@@   *@@*    =@@*        #@@-       @@@  @@@             
     *@@@*==+@@@.  +@@@*=+%@@@   @@@#==+%@@@    -@@:   *@@@+++++=  @@@@+++++.  @@@  .@@@%+==+*-     
       =@@@@@@@#    .*@@@@@%=    =%@@@@@@#:      @@    @@@@@@@@@%  @@@@@@@@@-  @@%    -#@@@@@@=     
                                                                                                    
                                                                                                                          
    """
    
    banner_text = """
    ╔═══════════════════════════════════════════════════════════════════╗
    ║                                                                   ║
    ║        🏠  DUBIZZLE REAL ESTATE SCRAPER v3.0  🏠                  ║
    ║                                                                   ║
    ║            Advanced Property Data Extraction Tool                 ║
    ║                                                                   ║
    ╚═══════════════════════════════════════════════════════════════════╝
    """
    
    console.print(ascii_art, style="bold red", justify="left")
    console.print(banner_text, style="bold red", justify="center")
    console.print("     Configure your property search parameters\n", style="dim white")


def display_search_summary(search_params):
    """
    Display a formatted summary of search parameters
    
    Args:
        search_params (dict): Dictionary of search parameters
    """
    table = Table(title="🔍 Search Configuration", box=box.ROUNDED, show_header=False)
    table.add_column("Parameter", style="cyan bold", width=20)
    table.add_column("Value", style="white", width=40)
    
    # Add rows
    purpose_text = PURPOSE_OPTIONS[search_params['purpose']]
    property_type_text = PROPERTY_TYPE_OPTIONS[search_params['property_type']]
    
    table.add_row("Purpose", purpose_text)
    table.add_row("Location", search_params['location'])
    table.add_row("Property Type", property_type_text)
    
    if search_params.get('area'):
        area_min, area_max = search_params['area']
        area_text = f"{area_min:,} - {area_max:,} sqm" if area_max else f"{area_min:,}+ sqm"
        table.add_row("Area Range", area_text)
    
    if search_params.get('price'):
        price_min, price_max = search_params['price']
        price_text = f"EGP {price_min:,} - {price_max:,}" if price_max else f"EGP {price_min:,}+"
        table.add_row("Price Range", price_text)
    
    table.add_row("Pages to Scrape", str(search_params.get('max_pages', DEFAULT_MAX_PAGES)))
    
    console.print("\n")
    console.print(table)
    console.print("\n")


def display_results_summary(stats, filename, pages_scraped):
    """
    Display a formatted summary of scraping results
    
    Args:
        stats (dict): Statistics dictionary
        filename (str): Output filename
        pages_scraped (int): Number of pages scraped
    """
    # Create summary table
    table = Table(title="📊 Scraping Results", box=box.DOUBLE, show_header=False)
    table.add_column("Metric", style="yellow bold", width=25)
    table.add_column("Value", style="green bold", width=35)
    
    table.add_row("Total Listings", f"{stats.get('total_count', 0):,}")
    table.add_row("Pages Scraped", str(pages_scraped))
    
    if stats.get('avg_price'):
        table.add_row("Average Price", f"EGP {stats['avg_price']:,.0f}")
        table.add_row("Median Price", f"EGP {stats['median_price']:,.0f}")
        table.add_row("Price Range", stats['price_range'])
    
    if stats.get('avg_area'):
        table.add_row("Average Area", f"{stats['avg_area']:,.0f} sqm")
    
    table.add_row("Excel File", filename)
    
    console.print("\n")
    console.print(table)
    console.print("\n")


def display_top_locations(stats, top_n=5):
    """
    Display top locations by listing count
    
    Args:
        stats (dict): Statistics dictionary with location breakdown
        top_n (int): Number of top locations to display
    """
    location_breakdown = stats.get('location_breakdown', {})
    
    if not location_breakdown:
        return
    
    # Sort by count
    sorted_locations = sorted(location_breakdown.items(), key=lambda x: x[1], reverse=True)[:top_n]
    
    table = Table(title=f"📍 Top {top_n} Locations", box=box.ROUNDED)
    table.add_column("Rank", style="cyan", justify="center", width=8)
    table.add_column("Location", style="white bold", width=35)
    table.add_column("Listings", style="green", justify="right", width=12)
    
    for idx, (location, count) in enumerate(sorted_locations, 1):
        table.add_row(str(idx), location, str(count))
    
    console.print(table)
    console.print("\n")


# ---------------------------------------------------------------------------
# Interactive Location Search with Live Suggestions
# ---------------------------------------------------------------------------

def _get_location_interactive() -> str:
    """
    Interactive location input with live autocomplete suggestions.

    Flow:
      1. User types a location name (partial or full)
      2. Suggestions are fetched from Dubizzle's API in real-time
      3. User selects from the list or types more to refine

    Returns:
        The selected location name string.
    """
    from location_search import fetch_location_suggestions, format_suggestion_display, get_suggestion_name

    console.print("\n  📍 [bold cyan]Location Search[/bold cyan]", style="")
    console.print("  Type a location name and press Enter to see suggestions.", style="dim")
    console.print("  You can refine your search if needed.\n", style="dim")

    while True:
        # Step 1: Get user's search query
        query_prompt = inquirer.prompt([
            inquirer.Text(
                'query',
                message=Fore.CYAN + "Search location (e.g., Maadi, New Cairo, Zamalek)" + Style.RESET_ALL,
                validate=lambda _, x: len(x.strip()) > 0 or "Please enter a location name",
            )
        ], theme=GreenPassion())

        if not query_prompt:
            console.print("\n✗ Cancelled!", style="bold red")
            exit(0)

        query = query_prompt['query'].strip()

        # Step 2: Fetch suggestions
        console.print(f"  🔍 Searching for '[bold]{query}[/bold]'...", style="cyan")
        suggestions = fetch_location_suggestions(query, max_results=15)

        if not suggestions:
            console.print("  ⚠ No suggestions found. Try a different spelling.", style="yellow")
            retry = inquirer.prompt([
                inquirer.Confirm('retry', message=Fore.YELLOW + "Try again?" + Style.RESET_ALL, default=True)
            ], theme=GreenPassion())
            if retry and retry['retry']:
                continue
            else:
                # Fall back to using the raw text
                console.print(f"  → Using '{query}' as-is", style="dim")
                return query

        # Step 3: Build choices from suggestions
        choices = []
        for s in suggestions:
            display = format_suggestion_display(s)
            name = get_suggestion_name(s)
            # Show the full path as the choice text, but store (display, name)
            choices.append((display, s))

        # Add options to search again or use raw text
        choices.append(("🔄 Search again with different text", "__RETRY__"))
        choices.append((f"✏️  Use '{query}' as-is (skip suggestions)", "__RAW__"))

        # Step 4: Let user select
        selection = inquirer.prompt([
            inquirer.List(
                'location',
                message=Fore.GREEN + f"Select a location ({len(suggestions)} results)" + Style.RESET_ALL,
                choices=choices,
            )
        ], theme=GreenPassion())

        if not selection:
            console.print("\n✗ Cancelled!", style="bold red")
            exit(0)

        picked = selection['location']

        if picked == "__RETRY__":
            continue
        elif picked == "__RAW__":
            console.print(f"  ✓ Using: [bold green]{query}[/bold green]")
            return query
        else:
            # picked is the suggestion dict
            location_name = get_suggestion_name(picked)
            location_display = format_suggestion_display(picked)
            console.print(f"  ✓ Selected: [bold green]{location_display}[/bold green]")
            return location_name


def get_user_inputs():
    """
    Get search parameters from user through interactive menu
    
    Returns:
        tuple: (PURPOSE, LOCATION, PROPERTY_TYPE, AREA, PRICE, MAX_PAGES)
    """
    display_banner()
    
    # Check if user wants to load saved config
    saved_configs = list_saved_configs()
    
    if saved_configs:
        use_saved = inquirer.prompt([
            inquirer.Confirm('use_saved',
                           message=Fore.CYAN + "Would you like to load a saved search configuration?" + Style.RESET_ALL,
                           default=False)
        ], theme=GreenPassion())
        
        if use_saved and use_saved['use_saved']:
            config_choice = inquirer.prompt([
                inquirer.List('config_name',
                            message=Fore.CYAN + "Select a saved configuration" + Style.RESET_ALL,
                            choices=saved_configs + ['[Cancel]'])
            ], theme=GreenPassion())
            
            if config_choice and config_choice['config_name'] != '[Cancel]':
                loaded_config = load_search_config(config_choice['config_name'])
                if loaded_config:
                    console.print("\n✓ Configuration loaded successfully!\n", style="bold green")
                    return (
                        loaded_config['purpose'],
                        loaded_config['location'],
                        loaded_config['property_type'],
                        loaded_config.get('area'),
                        loaded_config.get('price'),
                        loaded_config.get('max_pages', DEFAULT_MAX_PAGES)
                    )
    
    # ----- Purpose -----
    purpose_answer = inquirer.prompt([
        inquirer.List('purpose',
                     message=Fore.CYAN + "Select Property Purpose" + Style.RESET_ALL,
                     choices=PURPOSE_OPTIONS),
    ], theme=GreenPassion())

    if not purpose_answer:
        console.print("\n✗ Configuration cancelled!", style="bold red")
        exit(0)

    # ----- Location (interactive autocomplete) -----
    LOCATION = _get_location_interactive()

    # ----- Remaining questions -----
    remaining_questions = [
        inquirer.List('property_type',
                     message=Fore.CYAN + "Select Property Type" + Style.RESET_ALL,
                     choices=PROPERTY_TYPE_OPTIONS,
                     ),
        inquirer.Text('area_min',
                     message=Fore.CYAN + "Enter Minimum Area (sqm) [Optional - Press Enter to skip]" + Style.RESET_ALL,
                     default="0",
                     ),
        inquirer.Text('area_max',
                     message=Fore.CYAN + "Enter Maximum Area (sqm) [Optional - Press Enter to skip]" + Style.RESET_ALL,
                     default="Any",
                     ),
        inquirer.Text('price_min',
                     message=Fore.CYAN + "Enter Minimum Price (EGP) [Optional - Press Enter to skip]" + Style.RESET_ALL,
                     default="0",
                     ),
        inquirer.Text('price_max',
                     message=Fore.CYAN + "Enter Maximum Price (EGP) [Optional - Press Enter to skip]" + Style.RESET_ALL,
                     default="Any",
                     ),
        inquirer.Text('max_pages',
                     message=Fore.CYAN + f"How many pages to scrape? (1-{MAX_PAGE_LIMIT})" + Style.RESET_ALL,
                     default=str(DEFAULT_MAX_PAGES),
                     validate=lambda _, x: x.isdigit() and 1 <= int(x) <= MAX_PAGE_LIMIT or f"Enter a number between 1 and {MAX_PAGE_LIMIT}",
                     ),
    ]
    
    answers = inquirer.prompt(remaining_questions, theme=GreenPassion())
    
    if not answers:
        console.print("\n✗ Configuration cancelled!", style="bold red")
        exit(0)
    
    # Process answers into the required structure
    PURPOSE = PURPOSE_OPTIONS.index(purpose_answer['purpose'])
    PROPERTY_TYPE = PROPERTY_TYPE_OPTIONS.index(answers['property_type'])
    
    # Handle optional area
    AREA = None
    if answers['area_min'] and answers['area_max']:
        try:
            if answers['area_max'] == "Any":
                AREA = (int(answers['area_min']), None)
            else:
                AREA = (int(answers['area_min']), int(answers['area_max']))
        except ValueError:
            console.print("⚠ Invalid area values, skipping area filter", style="yellow")
    
    # Handle optional price
    PRICE = None
    if answers['price_min'] and answers['price_max']:
        try:
            if answers['price_max'] == "Any":
                PRICE = (int(answers['price_min']), None)
            else:
                PRICE = (int(answers['price_min']), int(answers['price_max']))
        except ValueError:
            console.print("⚠ Invalid price values, skipping price filter", style="yellow")
    
    # Get max pages
    MAX_PAGES = int(answers['max_pages'])
    
    # Ask if user wants to save this configuration
    save_config = inquirer.prompt([
        inquirer.Confirm('save',
                        message=Fore.CYAN + "Would you like to save this search configuration?" + Style.RESET_ALL,
                        default=False)
    ], theme=GreenPassion())
    
    if save_config and save_config['save']:
        from utils import save_search_config
        
        config_name = inquirer.prompt([
            inquirer.Text('name',
                         message=Fore.CYAN + "Enter a name for this configuration" + Style.RESET_ALL,
                         validate=lambda _, x: len(x.strip()) > 0 or "Name cannot be empty")
        ], theme=GreenPassion())
        
        if config_name:
            search_params = {
                'purpose': PURPOSE,
                'location': LOCATION,
                'property_type': PROPERTY_TYPE,
                'area': AREA,
                'price': PRICE,
                'max_pages': MAX_PAGES
            }
            save_search_config(config_name['name'], search_params)
    
    return PURPOSE, LOCATION, PROPERTY_TYPE, AREA, PRICE, MAX_PAGES


def create_progress_bar():
    """
    Create a rich progress bar for tracking scraping progress
    
    Returns:
        Progress: Rich progress bar instance
    """
    return Progress(
        SpinnerColumn(),
        TextColumn("[bold blue]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
        TimeRemainingColumn(),
        console=console
    )
