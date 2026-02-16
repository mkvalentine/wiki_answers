"""Wikipedia search via the MediaWiki Action API."""

import urllib.parse
import urllib.request
import json


WIKI_API = "https://en.wikipedia.org/w/api.php"


def search_wikipedia(query: str) -> str:
    """Search Wikipedia and return intro extracts from the top matching articles.

    Returns a formatted string with article titles and their introductory text.
    On error, returns an error message string (never raises).
    """
    try:
        # Step 1: Search for matching article titles
        search_params = urllib.parse.urlencode({
            "action": "query",
            "list": "search",
            "srsearch": query,
            "srlimit": "3",
            "format": "json",
        })
        search_url = f"{WIKI_API}?{search_params}"
        req = urllib.request.Request(search_url, headers={"User-Agent": "WikiQABot/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            search_data = json.loads(resp.read().decode())

        results = search_data.get("query", {}).get("search", [])
        if not results:
            return "No results found."

        titles = "|".join(r["title"] for r in results)

        # Step 2: Fetch intro extracts for the found titles
        extract_params = urllib.parse.urlencode({
            "action": "query",
            "prop": "extracts",
            "exintro": "true",
            "explaintext": "true",
            "titles": titles,
            "format": "json",
        })
        extract_url = f"{WIKI_API}?{extract_params}"
        req = urllib.request.Request(extract_url, headers={"User-Agent": "WikiQABot/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            extract_data = json.loads(resp.read().decode())

        pages = extract_data.get("query", {}).get("pages", {})

        # Step 3: Format the results
        output = []
        for page in pages.values():
            title = page.get("title", "Unknown")
            extract = page.get("extract", "").strip()
            if extract:
                url = "https://en.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
                output.append(f"## {title}\nURL: {url}\n{extract}")

        if not output:
            return "No results found."

        return "\n\n".join(output)

    except Exception as e:
        return f"Error searching Wikipedia: {e}"
