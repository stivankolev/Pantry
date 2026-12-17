"""Chefkoch-Erweiterung für die bestehende Streamlit/Python-App.

Die Suche bleibt im vorhandenen Python-Adapter. Das GitHub-Paket
(gamersi/chefkoch-api) wird über chefkoch_bridge.js für Zutatenangaben genutzt.
"""
from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

from recipe_api import search_chefkoch, get_chefkoch_recipe


def _normalize(value: str) -> str:
    value = (value or "").casefold().strip()
    value = value.replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    value = re.sub(r"\d+(?:[.,]\d+)?", " ", value)
    value = re.sub(r"[^a-z0-9 ]", " ", value)
    value = re.sub(r"\s+", " ", value).strip()
    # Häufige Mengen-/Zubereitungswörter sollen den Zutatenvergleich nicht stören.
    return re.sub(r"\b(frisch|gehackt|gewuerfelt|klein|gross|optional|etwas|nach bedarf)\b", " ", value).strip()


def find_chefkoch_recipes(available_ingredients, limit=8, searches=3):
    """Sucht über vorhandene Vorräte, lädt Zutaten und sortiert nach Treffern.

    Es werden höchstens `searches` Suchanfragen ausgeführt, damit die alte
    Scraper-Bibliothek nicht unkontrolliert sehr viele Seiten abruft.
    """
    available_original = [str(x).strip() for x in available_ingredients if str(x).strip()]
    available = {_normalize(x) for x in available_original}
    if not available:
        return {"available": True, "recipes": [], "message": "Keine Zutaten angegeben."}

    candidates = {}
    for ingredient in available_original[:max(1, searches)]:
        result = search_chefkoch(ingredient, limit=max(limit, 5))
        if not result.get("available"):
            if not candidates:
                return result
            continue
        for item in result.get("recipes", []):
            url = item.get("url", "")
            if url and url not in candidates:
                candidates[url] = item

    candidate_items = list(candidates.values())[:max(limit, 8)]
    with ThreadPoolExecutor(max_workers=4) as executor:
        details_by_url = dict(zip(
            [item["url"] for item in candidate_items],
            executor.map(
                get_chefkoch_recipe,
                [item["url"] for item in candidate_items],
            ),
        ))

    ranked = []
    for item in candidate_items:
        details = details_by_url[item["url"]]
        raw_ingredients = details.get("ingredients", [])
        names = []
        for entry in raw_ingredients:
            if isinstance(entry, dict):
                amount = str(entry.get("amount", "")).strip()
                name = str(entry.get("name", "")).strip()
                display = f"{amount} {name}".strip()
            else:
                display = str(entry).strip()
                name = display
            if name:
                names.append((name, display))

        matched = []
        missing = []
        for name, display in names:
            normalized_name = _normalize(name)
            # Vergleich ganzer normalisierter Begriffe, mit toleranter Teilwortprüfung.
            found = any(
                key and (key == normalized_name or key in normalized_name or normalized_name in key)
                for key in available
            )
            (matched if found else missing).append(display)

        total = len(names)
        count = len(matched)
        if count == 0:
            continue
        ranked.append({
            "name": item.get("name") or details.get("name") or "Chefkoch-Rezept",
            "url": item["url"],
            "zutaten": [display for _, display in names],
            "zutaten_übereinstimmung": count,
            "trefferquote": round((count / total) * 100) if total else 0,
            "fehlende_zutaten": missing,
            "matched_ingredients": matched,
        })

    ranked.sort(key=lambda recipe: (
        -recipe["zutaten_übereinstimmung"],
        -recipe["trefferquote"],
        recipe["name"].casefold(),
    ))
    return {"available": True, "recipes": ranked[:limit], "message": ""}
