"""
Live location search with autocomplete suggestions from Dubizzle's API.

Queries the Elasticsearch-based location index to provide real-time
suggestions as the user types, replicating the website's search behavior.
"""
import json
import urllib.request
import urllib.error
from typing import Optional

from config import BASE_URL

# Dubizzle / OLX Egypt Elasticsearch endpoint for location search
_SEARCH_URL = "https://search.olx.com.eg/_msearch"
_AUTH_TOKEN = "b2x4LWVnLXByb2R1Y3Rpb24tc2VhcmNoOn1nNDM2Q0R5QDJmWXs2alpHVGhGX0dEZjxJVSZKbnhL"
_INDEX = "olx-eg-production-locations-en"

# Cache to avoid duplicate API calls for the same query
_suggestion_cache: dict[str, list[dict]] = {}


def fetch_location_suggestions(query: str, max_results: int = 10) -> list[dict]:
    """
    Fetch location suggestions from Dubizzle's search API.

    Args:
        query: The partial location text typed by the user.
        max_results: Maximum number of suggestions to return.

    Returns:
        List of dicts with keys: 'name', 'path', 'level', 'display'.
        Empty list on any failure (fails silently so the CLI stays usable).
    """
    query = query.strip()
    if not query:
        return []

    # Check cache
    cache_key = query.lower()
    if cache_key in _suggestion_cache:
        return _suggestion_cache[cache_key]

    try:
        results = _query_elasticsearch(query, max_results)
        _suggestion_cache[cache_key] = results
        return results
    except Exception:
        return []


def _query_elasticsearch(query: str, max_results: int) -> list[dict]:
    """
    Send an NDJSON _msearch request to the Elasticsearch endpoint.

    Uses wildcard query on the keyword 'name' field with case-insensitive
    matching, sorted by location level (broader areas first) then score.
    """
    # Build the NDJSON body (two lines: index header + query)
    header_line = json.dumps({"index": _INDEX})

    # Wildcard query — works on keyword fields, case-insensitive
    query_line = json.dumps({
        "from": 0,
        "size": max_results,
        "query": {
            "wildcard": {
                "name": {
                    "value": f"{query}*",
                    "case_insensitive": True,
                }
            }
        },
        "sort": [
            {"level": {"order": "asc"}},  # Broader areas first (level 1 > 2 > 3)
            "_score",
        ],
    })

    body = f"{header_line}\n{query_line}\n"

    req = urllib.request.Request(
        _SEARCH_URL,
        data=body.encode("utf-8"),
        method="POST",
        headers={
            "Content-Type": "application/x-ndjson",
            "Authorization": f"Basic {_AUTH_TOKEN}",
            "Accept": "application/json",
        },
    )

    with urllib.request.urlopen(req, timeout=5) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    # Parse responses array
    results: list[dict] = []
    seen_names: set[str] = set()

    for response in data.get("responses", []):
        hits = response.get("hits", {}).get("hits", [])
        for hit in hits:
            source = hit.get("_source", {})
            name = source.get("name", "")
            if not name:
                continue

            # Build hierarchy path from the hierarchy array
            hierarchy = source.get("hierarchy", [])
            path_parts = [p.get("name", "") for p in hierarchy if p.get("name")]
            path = " > ".join(path_parts) if path_parts else name

            level = source.get("level", 0)

            # De-duplicate by full path
            dedup_key = path.lower()
            if dedup_key in seen_names:
                continue
            seen_names.add(dedup_key)

            results.append({
                "name": name,
                "path": path,
                "level": level,
                "display": path,
            })

    return results


def format_suggestion_display(suggestion: dict) -> str:
    """
    Format a suggestion for the CLI dropdown.

    Shows the full path so the user can distinguish between e.g.
    "Maadi" in Cairo vs "Maadi" in New Cairo > 5th Settlement.
    """
    return suggestion.get("display", suggestion.get("name", ""))


def get_suggestion_name(suggestion: dict) -> str:
    """Get the short name to use in the search field."""
    return suggestion.get("name", "")
