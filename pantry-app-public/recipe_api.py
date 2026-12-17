import requests
import re
import json
import subprocess
import shutil
from functools import lru_cache
from pathlib import Path
from html.parser import HTMLParser


class _LinkParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.current = None
        self.current_text = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.current = href
                self.current_text = []

    def handle_data(self, data):
        if self.current is not None:
            self.current_text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.current is not None:
            title = " ".join("".join(self.current_text).split())
            self.links.append((self.current, title))
            self.current = None
            self.current_text = []


JINA_READER_BASE = "https://r.jina.ai/http://"


@lru_cache(maxsize=128)
def _fetch_jina_reader(url, timeout=25):
    response = requests.get(
        f"{JINA_READER_BASE}{url.removeprefix('http://').removeprefix('https://')}",
        timeout=timeout,
        headers={
            "User-Agent": "Kuehlschrankrezept-Generator/1.0",
            "Accept": "text/plain",
        },
    )
    response.raise_for_status()
    return response.text


def _parse_jina_search(markdown, limit):
    recipes = []
    seen = set()
    for line in markdown.splitlines():
        url_match = re.search(
            r"https://www\.chefkoch\.de/rezepte/\d+/[^)\s]+\.html",
            line,
        )
        if not url_match:
            continue
        url = url_match.group(0)
        if url in seen:
            continue
        title_match = re.search(r"###\s+(.+?)\s+_[^\s]+", line)
        title = title_match.group(1).strip() if title_match else ""
        if not title:
            title = url.rsplit("/", 1)[-1].removesuffix(".html").replace("-", " ")
        seen.add(url)
        recipes.append({"name": title, "url": url})
        if len(recipes) >= limit:
            break
    return recipes


def _parse_jina_recipe(markdown, url):
    title_match = re.search(r"^Title:\s*(.+)$", markdown, flags=re.M)
    name = title_match.group(1).strip() if title_match else ""
    ingredients = []
    inside_ingredients = False

    for line in markdown.splitlines():
        if line.strip() == "## Zutaten":
            inside_ingredients = True
            continue
        if inside_ingredients and line.startswith("## "):
            break
        if not inside_ingredients:
            continue
        ingredient_match = re.match(
            r"^!\[[^\]]*\]\([^)]+\)(.+)$",
            line.strip(),
        )
        if ingredient_match:
            ingredient = ingredient_match.group(1).strip()
            if ingredient:
                ingredients.append(ingredient)

    return {
        "url": url,
        "name": name,
        "ingredients": ingredients,
        "source": "chefkoch-jina-reader",
    }


def search_chefkoch(query, limit=6, timeout=12):
    """Sucht Rezepte auf Chefkoch und liefert Titel sowie Direktlinks."""
    search_url = (
        f"https://www.chefkoch.de/rs/s0/{requests.utils.quote(query)}/Rezepte.html"
    )
    try:
        markdown = _fetch_jina_reader(search_url, timeout)
        recipes = _parse_jina_search(markdown, limit)
        if recipes:
            return {"available": True, "recipes": recipes}
    except requests.RequestException:
        pass

    try:
        response = requests.get(
            search_url,
            timeout=timeout,
            headers={"User-Agent": "Kuehlschrankrezept-Generator/1.0"},
        )
        response.raise_for_status()
    except requests.RequestException as error:
        return {"available": False, "message": f"Chefkoch nicht erreichbar: {error}"}

    parser = _LinkParser()
    parser.feed(response.text)
    recipes = []
    seen = set()
    for href, title in parser.links:
        if "/rezepte/" not in href or len(title) < 3:
            continue
        full_url = href if href.startswith("http") else "https://www.chefkoch.de" + href
        if full_url in seen:
            continue
        seen.add(full_url)
        recipes.append({"name": title, "url": full_url})
        if len(recipes) >= limit:
            break

    if not recipes:
        return {
            "available": True,
            "recipes": [],
            "message": "Keine Rezepte auf Chefkoch gefunden.",
        }
    return {"available": True, "recipes": recipes}


def _get_recipe_from_github_package(url, timeout=25):
    """Ruft Zutaten über gamersi/chefkoch-api ab, sofern Node + Paket installiert sind."""
    node = shutil.which("node")
    bridge = Path(__file__).resolve().parent / "chefkoch_bridge.js"
    if not node or not bridge.exists():
        return None
    try:
        result = subprocess.run(
            [node, str(bridge), url],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=True,
        )
        payload = json.loads(result.stdout)
        ingredients = []
        for item in payload.get("ingredients", []):
            name = str(item.get("name", "")).strip()
            amount = str(item.get("amount", "")).strip()
            if name:
                ingredients.append({"name": name, "amount": amount})
        if ingredients:
            return {
                "url": url,
                "name": payload.get("name", ""),
                "ingredients": ingredients,
                "source": "gamersi/chefkoch-api",
            }
    except (subprocess.SubprocessError, json.JSONDecodeError, OSError):
        pass
    return None


def get_chefkoch_recipe(url, timeout=12):
    """Lädt Zutaten über Jina, danach über das GitHub-Paket und JSON-LD."""
    try:
        markdown = _fetch_jina_reader(url, timeout)
        recipe = _parse_jina_recipe(markdown, url)
        if recipe["ingredients"]:
            return recipe
    except requests.RequestException:
        pass

    github_result = _get_recipe_from_github_package(url)
    if github_result:
        return github_result
    try:
        response = requests.get(
            url,
            timeout=timeout,
            headers={"User-Agent": "Kuehlschrankrezept-Generator/1.0"},
        )
        response.raise_for_status()
    except requests.RequestException as error:
        return {"url": url, "ingredients": [], "error": str(error)}

    for match in re.finditer(
        r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        response.text,
        flags=re.I | re.S,
    ):
        try:
            payload = json.loads(match.group(1))
        except json.JSONDecodeError:
            continue

        nodes = payload if isinstance(payload, list) else [payload]
        for node in nodes:
            if isinstance(node, dict) and "@graph" in node:
                nodes.extend(node["@graph"])

        for node in nodes:
            if not isinstance(node, dict):
                continue
            node_type = node.get("@type", "")
            node_types = node_type if isinstance(node_type, list) else [node_type]
            if "Recipe" not in node_types:
                continue
            return {
                "url": url,
                "name": node.get("name", ""),
                "ingredients": [
                    item.strip()
                    for item in node.get("recipeIngredient", [])
                    if isinstance(item, str) and item.strip()
                ],
                "description": node.get("description", ""),
                "time": node.get("totalTime", ""),
                "source": "chefkoch-jsonld-fallback",
            }

    return {"url": url, "ingredients": [], "error": "Keine strukturierten Rezeptdaten gefunden"}
