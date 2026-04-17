"""
Utility functions for the Dubizzle scraper
"""
from datetime import datetime, timedelta
import re
import json
import os
from colorama import Fore, Style


def parse_relative_date(date_text):
    """
    Convert relative date strings like '3 days ago' to actual dates
    
    Args:
        date_text (str): Relative date string
        
    Returns:
        str: Formatted date string (YYYY-MM-DD) or original text if unable to parse
    """
    if not date_text or date_text == 'N/A':
        return 'N/A'
    
    now = datetime.now()
    text = date_text.lower().strip()
    
    try:
        # Match patterns like "5 minutes ago", "2 hours ago", "3 days ago", etc.
        match = re.match(r'(\d+)\s+(second|minute|hour|day|week|month|year)s?\s+ago', text)
        if match:
            amount = int(match.group(1))
            unit = match.group(2)
            
            if unit == 'second':
                result = now - timedelta(seconds=amount)
            elif unit == 'minute':
                result = now - timedelta(minutes=amount)
            elif unit == 'hour':
                result = now - timedelta(hours=amount)
            elif unit == 'day':
                result = now - timedelta(days=amount)
            elif unit == 'week':
                result = now - timedelta(weeks=amount)
            elif unit == 'month':
                result = now - timedelta(days=amount * 30)
            elif unit == 'year':
                result = now - timedelta(days=amount * 365)
            else:
                return date_text
            
            return result.strftime('%Y-%m-%d')
        
        # Handle "yesterday", "today", "just now"
        if 'yesterday' in text:
            return (now - timedelta(days=1)).strftime('%Y-%m-%d')
        elif 'today' in text or 'just now' in text:
            return now.strftime('%Y-%m-%d')
        
        return date_text
    except Exception:
        return date_text


def format_price(price):
    """
    Format price with thousand separators
    
    Args:
        price (int/float): Price value
        
    Returns:
        str: Formatted price string
    """
    if price and price > 0:
        return f"EGP {price:,.0f}"
    return "N/A"


def clean_price_string(price_text):
    """
    Extract numeric value from price string
    
    Args:
        price_text (str): Price text with currency symbols
        
    Returns:
        int: Numerical price value
    """
    if not price_text:
        return 0
    
    price_clean = re.sub(r'[^\d]', '', price_text)
    return int(price_clean) if price_clean else 0


def save_search_config(config_name, search_params):
    """
    Save search configuration to a JSON file
    
    Args:
        config_name (str): Name for the configuration
        search_params (dict): Search parameters to save
    """
    config_dir = "saved_searches"
    os.makedirs(config_dir, exist_ok=True)
    
    filepath = os.path.join(config_dir, f"{config_name}.json")
    
    with open(filepath, 'w') as f:
        json.dump(search_params, f, indent=4)
    
    print(Fore.GREEN + f"✓ Configuration saved as: {filepath}")


def load_search_config(config_name):
    """
    Load search configuration from a JSON file
    
    Args:
        config_name (str): Name of the configuration to load
        
    Returns:
        dict: Search parameters or None if not found
    """
    config_dir = "saved_searches"
    filepath = os.path.join(config_dir, f"{config_name}.json")
    
    if not os.path.exists(filepath):
        return None
    
    with open(filepath, 'r') as f:
        return json.load(f)


def list_saved_configs():
    """
    List all saved search configurations
    
    Returns:
        list: List of configuration names
    """
    config_dir = "saved_searches"
    if not os.path.exists(config_dir):
        return []
    
    configs = [f.replace('.json', '') for f in os.listdir(config_dir) if f.endswith('.json')]
    return configs


def calculate_statistics(listings):
    """
    Calculate statistics from listings data
    
    Args:
        listings (list): List of listing dictionaries
        
    Returns:
        dict: Statistics dictionary
    """
    if not listings:
        return {}
    
    stats = {
        'total_count': len(listings),
        'avg_price': 0,
        'min_price': 0,
        'max_price': 0,
        'median_price': 0,
        'price_range': 'N/A',
        'avg_area': 0,
        'property_type_breakdown': {},
        'location_breakdown': {},
        'listings_by_company': {}
    }
    
    # Price statistics
    prices = [l.get('price', 0) for l in listings if l.get('price', 0) > 0]
    if prices:
        stats['avg_price'] = sum(prices) / len(prices)
        stats['min_price'] = min(prices)
        stats['max_price'] = max(prices)
        prices_sorted = sorted(prices)
        mid = len(prices_sorted) // 2
        stats['median_price'] = (prices_sorted[mid] + prices_sorted[~mid]) / 2
        stats['price_range'] = f"EGP {stats['min_price']:,} — EGP {stats['max_price']:,}"
    
    # Area statistics
    areas = []
    for l in listings:
        area_str = l.get('area', 'N/A')
        if area_str != 'N/A':
            # Extract number from area string (e.g., "150 sqm" -> 150)
            area_match = re.search(r'(\d+)', str(area_str))
            if area_match:
                areas.append(int(area_match.group(1)))
    
    if areas:
        stats['avg_area'] = sum(areas) / len(areas)
    
    # Location breakdown
    for listing in listings:
        loc = listing.get('location', 'Unknown')
        stats['location_breakdown'][loc] = stats['location_breakdown'].get(loc, 0) + 1
    
    # Company breakdown
    for listing in listings:
        company = listing.get('company', 'Private')
        stats['listings_by_company'][company] = stats['listings_by_company'].get(company, 0) + 1
    
    return stats


def print_separator(char="━", length=70, color=Fore.CYAN):
    """Print a colored separator line"""
    print(color + char * length + Style.RESET_ALL)


def print_success(message):
    """Print a success message"""
    print(Fore.GREEN + Style.BRIGHT + f"✓ {message}" + Style.RESET_ALL)


def print_error(message):
    """Print an error message"""
    print(Fore.RED + Style.BRIGHT + f"✗ {message}" + Style.RESET_ALL)


def print_warning(message):
    """Print a warning message"""
    print(Fore.YELLOW + f"⚠ {message}" + Style.RESET_ALL)


def print_info(message):
    """Print an info message"""
    print(Fore.CYAN + f"ℹ {message}" + Style.RESET_ALL)
