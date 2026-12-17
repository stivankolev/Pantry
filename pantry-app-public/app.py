import re
from base64 import b64encode
from pathlib import Path
import socket
from urllib.parse import quote

import requests
import streamlit as st
import streamlit.components.v1 as components
import pydeck as pdk
import math
import numpy as np
import zxingcpp
from PIL import Image
from deep_translator import MyMemoryTranslator

from recipe_api import get_chefkoch_recipe, search_chefkoch
from chefkoch_addon import find_chefkoch_recipes
from recipe_engine import export_recipes, find_recipes, init_database, log_chat

socket.setdefaulttimeout(5)

LOGO_PATH = Path(__file__).resolve().parent / "logo.png"
FRIDGE_PATH = Path(__file__).resolve().parent / "fridge.png"
LOGO_TEXT_PATH = Path(__file__).resolve().parent / "logo-text.png"
LOGO_TEXT_BLACK_PATH = Path(__file__).resolve().parent / "logo-text-black.png"


LANGUAGES = {
    "Deutsch": "de",
    "English": "en",
    "Français": "fr",
    "Español": "es",
    "Italiano": "it",
    "Türkçe": "tr",
    "Polski": "pl",
}

TRANSLATIONS = {
    "de": {
        "title": "Was kochen wir heute?",
        "subtitle": "Nutze die Zutaten, die du schon zu Hause hast.",
        "pantry": "Deine Vorräte",
        "add": "Zutat hinzufügen",
        "placeholder": "Z. B. Tomaten, Eier",
        "scan": "Foto scannen",
        "barcode": "Barcode suchen",
        "upload": "Kühlschrankfoto",
        "upload_help": "JPG, PNG oder WEBP",
        "find": "Rezepte finden",
        "discover": "Entdecken",
        "saved": "Gespeichert",
        "shopping": "Einkaufsliste",
        "filters": "Filter",
        "recommended": "Empfohlen für dich",
        "recipes": "Rezepte",
        "calories": "kcal",
        "minutes": "Min",
        "missing": "Fehlt",
        "add_missing": "Zur Liste",
        "no_ingredients": "Füge mindestens eine Zutat hinzu.",
        "no_recipes": "Keine passenden Rezepte gefunden.",
        "found": "passende Rezepte gefunden",
        "all_present": "Alles vorhanden",
        "favorite": "Rezept gespeichert",
        "language": "Sprache",
        "allergy": "Allergien",
        "allergy_placeholder": "z. B. Gluten, Laktose",
        "time": "Zeit",
        "style": "Ernährung",
        "location": "In der Nähe",
        "location_caption": "Finde Supermärkte in deiner Umgebung.",
        "address": "Ort oder Adresse",
        "address_placeholder": "Musterstraße 1, Berlin",
        "use_address": "Adresse verwenden",
        "address_error": "Die Adresse konnte nicht gefunden werden.",
        "use_location": "Meinen Standort verwenden",
        "no_markets": "Keine Supermärkte in 5 km gefunden.",
        "list_empty": "Noch keine fehlenden Zutaten.",
        "clear": "Liste leeren",
        "export": "Als Text exportieren",
        "chefkoch": "Weitere Rezepte",
        "open": "Rezept öffnen",
        "barcode_placeholder": "EAN/Barcode eingeben",
        "barcode_error": "Keine Produktinformationen gefunden.",
    },
    "en": {
        "title": "What shall we cook?",
        "subtitle": "Use the ingredients you already have at home.",
        "pantry": "Your pantry",
        "add": "Add ingredient",
        "placeholder": "E.g. tomatoes, eggs",
        "scan": "Scan photo",
        "barcode": "Look up barcode",
        "upload": "Fridge photo",
        "upload_help": "JPG, PNG or WEBP",
        "find": "Find recipes",
        "discover": "Discover",
        "saved": "Saved",
        "shopping": "Shopping list",
        "filters": "Filters",
        "recommended": "Recommended for you",
        "recipes": "recipes",
        "calories": "kcal",
        "minutes": "min",
        "missing": "Missing",
        "add_missing": "Add",
        "no_ingredients": "Add at least one ingredient.",
        "no_recipes": "No matching recipes found.",
        "found": "matching recipes found",
        "all_present": "Everything is available",
        "favorite": "Recipe saved",
        "language": "Language",
        "allergy": "Allergies",
        "allergy_placeholder": "e.g. gluten, lactose",
        "time": "Time",
        "style": "Diet",
        "location": "Nearby",
        "location_caption": "Find supermarkets around you.",
        "address": "City or address",
        "address_placeholder": "221B Baker Street, London",
        "use_address": "Use address",
        "address_error": "The address could not be found.",
        "use_location": "Use my location",
        "no_markets": "No supermarkets found within 5 km.",
        "list_empty": "No missing ingredients yet.",
        "clear": "Clear list",
        "export": "Export as text",
        "chefkoch": "More recipes",
        "open": "Open recipe",
        "barcode_placeholder": "Enter EAN/barcode",
        "barcode_error": "No product information found.",
    },
}

for code in ("fr", "es", "it", "tr", "pl"):
    base = dict(TRANSLATIONS["en"])
    if code == "fr":
        base.update({"title": "Que cuisinons-nous ?", "subtitle": "Utilisez les ingrédients que vous avez déjà.",
                     "pantry": "Vos provisions", "scan": "Scanner une photo", "find": "Trouver des recettes",
                     "discover": "Découvrir", "saved": "Favoris", "shopping": "Liste de courses",
                     "recommended": "Recommandé pour vous", "language": "Langue", "location": "À proximité",
                     "no_ingredients": "Ajoutez au moins un ingrédient.", "placeholder": "Ex. tomates, œufs",
                     "recipes": "recettes", "missing": "Manquant", "clear": "Effacer"})
    elif code == "es":
        base.update({"title": "¿Qué cocinamos hoy?", "subtitle": "Usa los ingredientes que ya tienes.",
                     "pantry": "Tu despensa", "scan": "Escanear foto", "find": "Buscar recetas",
                     "discover": "Descubrir", "saved": "Guardados", "shopping": "Lista de compra",
                     "recommended": "Recomendado para ti", "language": "Idioma", "location": "Cerca",
                     "no_ingredients": "Añade al menos un ingrediente.", "placeholder": "Ej. tomates, huevos",
                     "recipes": "recetas", "missing": "Falta", "clear": "Vaciar"})
    elif code == "it":
        base.update({"title": "Cosa cuciniamo?", "subtitle": "Usa gli ingredienti che hai già in casa.",
                     "pantry": "La tua dispensa", "scan": "Scansiona foto", "find": "Trova ricette",
                     "discover": "Scopri", "saved": "Salvati", "shopping": "Lista della spesa",
                     "recommended": "Consigliato per te", "language": "Lingua", "location": "Vicino",
                     "no_ingredients": "Aggiungi almeno un ingrediente.", "placeholder": "Es. pomodori, uova",
                     "recipes": "ricette", "missing": "Manca", "clear": "Svuota"})
    elif code == "tr":
        base.update({"title": "Bugün ne pişirelim?", "subtitle": "Evde zaten olan malzemeleri kullan.",
                     "pantry": "Dolabın", "scan": "Fotoğraf tara", "find": "Tarif bul",
                     "discover": "Keşfet", "saved": "Kaydedilenler", "shopping": "Alışveriş listesi",
                     "recommended": "Senin için önerilenler", "language": "Dil", "location": "Yakınlarda",
                     "no_ingredients": "En az bir malzeme ekle.", "placeholder": "Örn. domates, yumurta",
                     "recipes": "tarif", "missing": "Eksik", "clear": "Listeyi temizle"})
    else:
        base.update({"title": "Co dzisiaj ugotujemy?", "subtitle": "Użyj składników, które masz w domu.",
                     "pantry": "Twoja spiżarnia", "scan": "Skanuj zdjęcie", "find": "Znajdź przepisy",
                     "discover": "Odkrywaj", "saved": "Zapisane", "shopping": "Lista zakupów",
                     "recommended": "Polecane dla ciebie", "language": "Język", "location": "W pobliżu",
                     "no_ingredients": "Dodaj co najmniej jeden składnik.", "placeholder": "Np. pomidory, jajka",
                     "recipes": "przepisy", "missing": "Brakuje", "clear": "Wyczyść"})
    TRANSLATIONS[code] = base


CALORIES = {
    "Spaghetti Bolognese": 610,
    "Gemüsepfanne": 340,
    "Omelett": 280,
    "Kartoffelsalat": 420,
    "Tomatensuppe": 210,
    "Nudelauflauf": 540,
    "Linsen-Curry": 460,
    "Hähnchenbrust mit Reis": 520,
    "Avocado-Toast": 310,
    "Pancakes": 390,
    "Ofengemüse": 290,
    "Gurkensalat": 180,
}

TARGET_LANGUAGE_CODES = {
    "de": "de-DE",
    "en": "en-US",
    "fr": "fr-FR",
    "es": "es-ES",
    "it": "it-IT",
    "tr": "tr-TR",
    "pl": "pl-PL",
}

DETAIL_LABELS = {
    "de": {"ingredients": "Zutaten", "preparation": "Zubereitung", "back": "Zurück zur Übersicht"},
    "en": {"ingredients": "Ingredients", "preparation": "Preparation", "back": "Back to overview"},
    "fr": {"ingredients": "Ingrédients", "preparation": "Préparation", "back": "Retour à la liste"},
    "es": {"ingredients": "Ingredientes", "preparation": "Preparación", "back": "Volver al resumen"},
    "it": {"ingredients": "Ingredienti", "preparation": "Preparazione", "back": "Torna alla panoramica"},
    "tr": {"ingredients": "Malzemeler", "preparation": "Hazırlanışı", "back": "Özet'e dön"},
    "pl": {"ingredients": "Składniki", "preparation": "Przygotowanie", "back": "Wróć do przeglądu"},
}

ENGLISH_RECIPE_TRANSLATIONS = {
    "Spaghetti Bolognese": {
        "name": "Spaghetti Bolognese", "description": "Classic Italian dish with fresh tomato sauce.",
        "style": "meat", "difficulty": "medium",
        "ingredients": ["Spaghetti", "Ground beef", "Tomatoes", "Onion", "Garlic", "Bell pepper"],
        "steps": [
            "Cook the spaghetti in salted water according to the package instructions.",
            "Finely chop the onion, garlic and bell pepper.",
            "Brown the ground beef with the vegetables, add the tomatoes and simmer for 10 minutes.",
            "Drain the spaghetti, mix with the sauce and serve immediately.",
        ],
    },
    "Gemüsepfanne": {
        "name": "Vegetable Pan", "description": "Healthy and quick dish with seasonal vegetables.",
        "style": "vegan", "difficulty": "easy",
        "ingredients": ["Zucchini", "Bell pepper", "Onion", "Garlic", "Mushrooms", "Olive oil"],
        "steps": [
            "Cut the zucchini, bell pepper, onion and mushrooms into strips.",
            "Heat olive oil in a pan and fry the vegetables over medium heat.",
            "Add the garlic and cook for another 5–8 minutes.",
            "Season with salt and pepper and serve hot.",
        ],
    },
    "Omelett": {
        "name": "Omelet", "description": "Quick breakfast or dinner with fresh vegetables.",
        "style": "vegetarian", "difficulty": "easy",
        "ingredients": ["Eggs", "Milk", "Salt", "Pepper", "Onion", "Bell pepper"],
        "steps": [
            "Whisk the eggs, milk, salt and pepper thoroughly.",
            "Finely chop the onion and bell pepper and sauté them in a pan.",
            "Pour the egg mixture over the vegetables and cook over medium heat.",
            "Carefully turn or fold the omelet and serve.",
        ],
    },
    "Kartoffelsalat": {
        "name": "Potato Salad", "description": "Traditional German potato salad with a savory dressing.",
        "style": "vegetarian", "difficulty": "medium",
        "ingredients": ["Potatoes", "Onion", "Vinegar", "Oil", "Salt", "Pepper"],
        "steps": [
            "Cook the potatoes in salted water, drain and let them cool slightly.",
            "Peel the potatoes and cut them into slices.",
            "Finely dice the onion and mix it with vinegar, oil, salt and pepper.",
            "Pour the dressing over the warm potatoes, mix well and let it rest.",
        ],
    },
    "Tomatensuppe": {
        "name": "Tomato Soup", "description": "Spiced tomato soup with a simple preparation.",
        "style": "vegan", "difficulty": "easy",
        "ingredients": ["Tomatoes", "Onion", "Garlic", "Vegetable broth", "Olive oil"],
        "steps": [
            "Finely dice the onion and garlic.",
            "Sauté both in olive oil until translucent.",
            "Add the tomatoes and vegetable broth and simmer for 15 minutes.",
            "Blend the soup, season and serve hot.",
        ],
    },
    "Nudelauflauf": {
        "name": "Pasta Bake", "description": "Hearty casserole with cheese and tomatoes.",
        "style": "vegetarian", "difficulty": "medium",
        "ingredients": ["Pasta", "Milk", "Cheese", "Egg", "Onion", "Tomatoes"],
        "steps": [
            "Cook the pasta in salted water until al dente, then drain.",
            "Dice the onion, chop the tomatoes and mix both with the pasta.",
            "Whisk together the milk, egg and cheese, then combine with the pasta.",
            "Place in a baking dish and bake at 180 °C for about 25 minutes.",
        ],
    },
    "Linsen-Curry": {
        "name": "Lentil Curry", "description": "Hearty curry with lentils and coconut milk.",
        "style": "vegan", "difficulty": "medium",
        "ingredients": ["Lentils", "Coconut milk", "Tomatoes", "Onion", "Garlic", "Curry powder"],
        "steps": [
            "Finely chop the onion and garlic.",
            "Briefly roast both with curry powder in a pot.",
            "Add the lentils, tomatoes and coconut milk.",
            "Simmer for 20–25 minutes until the lentils are tender.",
        ],
    },
    "Hähnchenbrust mit Reis": {
        "name": "Chicken Breast with Rice", "description": "Juicy chicken breast with seasoned paprika rice.",
        "style": "meat", "difficulty": "medium",
        "ingredients": ["Chicken", "Rice", "Bell pepper", "Onion", "Olive oil", "Paprika powder"],
        "steps": [
            "Cook the rice according to the package instructions.",
            "Dice the chicken and season it with paprika powder.",
            "Sauté the onion and bell pepper in olive oil, then add and cook the chicken.",
            "Fold in the rice and serve everything hot.",
        ],
    },
    "Avocado-Toast": {
        "name": "Avocado Toast", "description": "Quick toast with avocado and lemon.",
        "style": "vegan", "difficulty": "easy",
        "ingredients": ["Bread", "Avocado", "Lemon", "Salt", "Pepper"],
        "steps": [
            "Toast the bread until golden brown.",
            "Halve the avocado, remove the flesh and mash it with lemon juice.",
            "Season the avocado cream with salt and pepper.",
            "Spread it on the toast and serve immediately.",
        ],
    },
    "Pancakes": {
        "name": "Pancakes", "description": "Fluffy pancakes for a sweet breakfast.",
        "style": "vegetarian", "difficulty": "easy",
        "ingredients": ["Flour", "Milk", "Eggs", "Sugar", "Baking powder", "Butter"],
        "steps": [
            "Mix the flour, milk, eggs, sugar and baking powder into a smooth batter.",
            "Lightly grease a pan with butter and heat it.",
            "Pour a ladle of batter into the pan and cook until golden on both sides.",
            "Serve the pancakes warm.",
        ],
    },
    "Ofengemüse": {
        "name": "Roasted Vegetables", "description": "Colorful roasted vegetables with rosemary.",
        "style": "vegan", "difficulty": "easy",
        "ingredients": ["Potatoes", "Zucchini", "Bell pepper", "Onion", "Olive oil", "Rosemary"],
        "steps": [
            "Cut the potatoes, zucchini, bell pepper and onion into equal-sized pieces.",
            "Mix the vegetables with olive oil, rosemary, salt and pepper.",
            "Spread on a baking tray and roast at 200 °C for about 35 minutes.",
            "Turn once during cooking and serve hot.",
        ],
    },
    "Gurkensalat": {
        "name": "Cucumber Salad", "description": "Fresh, quick cucumber salad.",
        "style": "vegan", "difficulty": "easy",
        "ingredients": ["Cucumber", "Vinegar", "Oil", "Onion", "Salt", "Pepper"],
        "steps": [
            "Thinly slice the cucumber with a mandoline or knife.",
            "Finely dice the onion.",
            "Mix the vinegar, oil, salt and pepper into a dressing.",
            "Pour the dressing over the cucumber and onion and mix well.",
        ],
    },
}


@st.cache_data(show_spinner=False)
def translate_recipe(recipe, language_code):
    if language_code == "de":
        return {**recipe, "_source_name": recipe["name"]}
    if language_code == "en":
        translation = ENGLISH_RECIPE_TRANSLATIONS[recipe["name"]]
        missing = [
            translation["ingredients"][recipe["zutaten"].index(item)]
            for item in recipe["fehlende_zutaten"]
        ]
        return {
            **recipe,
            "name": translation["name"],
            "beschreibung": translation["description"],
            "kochstil": translation["style"],
            "schwierigkeit": translation["difficulty"],
            "zutaten": translation["ingredients"],
            "schritte": translation["steps"],
            "fehlende_zutaten": missing,
            "_source_name": recipe["name"],
        }

    translator = MyMemoryTranslator(
        source="de-DE",
        target=TARGET_LANGUAGE_CODES[language_code],
    )
    texts = [
        recipe["name"],
        recipe["beschreibung"],
        recipe["kochstil"],
        recipe["schwierigkeit"],
        *recipe["zutaten"],
        *recipe["schritte"],
        *recipe["fehlende_zutaten"],
    ]
    translated = translator.translate_batch(texts)
    cursor = 0

    def take(count):
        nonlocal cursor
        values = translated[cursor:cursor + count]
        cursor += count
        return values

    name = take(1)[0]
    description = take(1)[0]
    cooking_style = take(1)[0]
    difficulty = take(1)[0]
    ingredients = take(len(recipe["zutaten"]))
    steps = take(len(recipe["schritte"]))
    missing = take(len(recipe["fehlende_zutaten"]))

    return {
        **recipe,
        "name": name,
        "beschreibung": description,
        "kochstil": cooking_style,
        "schwierigkeit": difficulty,
        "zutaten": ingredients,
        "schritte": steps,
        "fehlende_zutaten": missing,
        "_source_name": recipe["name"],
    }


@st.cache_data(show_spinner=False)
def translate_ingredients_to_german(ingredients, language_code):
    if language_code == "de":
        return ingredients
    translator = MyMemoryTranslator(
        source=TARGET_LANGUAGE_CODES[language_code],
        target="de-DE",
    )
    return translator.translate_batch(ingredients)

INGREDIENT_NUTRITION_100G = {
    "Avocado": {"calories": 160, "protein": 2.0, "carbs": 8.5, "fat": 14.7},
    "Brot": {"calories": 265, "protein": 9.0, "carbs": 49.0, "fat": 3.2},
    "Butter": {"calories": 717, "protein": 0.9, "carbs": 0.1, "fat": 81.1},
    "Ei": {"calories": 143, "protein": 12.6, "carbs": 0.7, "fat": 9.5},
    "Eier": {"calories": 143, "protein": 12.6, "carbs": 0.7, "fat": 9.5},
    "Gurke": {"calories": 15, "protein": 0.7, "carbs": 3.6, "fat": 0.1},
    "Hähnchen": {"calories": 165, "protein": 31.0, "carbs": 0.0, "fat": 3.6},
    "Kartoffeln": {"calories": 77, "protein": 2.0, "carbs": 17.0, "fat": 0.1},
    "Käse": {"calories": 402, "protein": 25.0, "carbs": 1.3, "fat": 33.0},
    "Linsen": {"calories": 116, "protein": 9.0, "carbs": 20.0, "fat": 0.4},
    "Milch": {"calories": 61, "protein": 3.2, "carbs": 4.8, "fat": 3.3},
    "Nudeln": {"calories": 131, "protein": 5.0, "carbs": 25.0, "fat": 1.1},
    "Paprika": {"calories": 31, "protein": 1.0, "carbs": 6.0, "fat": 0.3},
    "Pilze": {"calories": 22, "protein": 3.1, "carbs": 3.3, "fat": 0.3},
    "Reis": {"calories": 130, "protein": 2.7, "carbs": 28.2, "fat": 0.3},
    "Tomaten": {"calories": 18, "protein": 0.9, "carbs": 3.9, "fat": 0.2},
    "Zwiebel": {"calories": 40, "protein": 1.1, "carbs": 9.3, "fat": 0.1},
    "Zitrone": {"calories": 29, "protein": 1.1, "carbs": 9.3, "fat": 0.3},
    "Zucchini": {"calories": 17, "protein": 1.2, "carbs": 3.1, "fat": 0.3},
}

KNOWN_INGREDIENTS = [
    "Avocado", "Brot", "Butter", "Ei", "Eier", "Essig", "Gurke", "Hähnchen",
    "Hackfleisch", "Kartoffeln", "Knoblauch", "Käse", "Linsen", "Milch",
    "Nudeln", "Olivenöl", "Orange", "Paprika", "Pilze", "Reis", "Salz",
    "Tomaten", "Zwiebel", "Zitrone", "Zucchini",
]

CLIP_LABELS = {
    "a fresh red tomato": "Tomaten",
    "fresh tomatoes": "Tomaten",
    "a red bell pepper": "Paprika",
    "bell peppers": "Paprika",
    "a cucumber": "Gurke",
    "a fresh onion": "Zwiebel",
    "potatoes": "Kartoffeln",
    "garlic": "Knoblauch",
    "mushrooms": "Pilze",
    "chicken meat": "Hähnchen",
    "ground meat": "Hackfleisch",
    "eggs": "Eier",
    "a bottle of milk": "Milch",
    "cheese": "Käse",
    "bread": "Brot",
    "pasta": "Nudeln",
    "rice": "Reis",
    "an avocado": "Avocado",
    "a lemon": "Zitrone",
    "an orange": "Orange",
    "zucchini": "Zucchini",
    "butter": "Butter",
    "a bottle of olive oil": "Olivenöl",
}


def geocode_address(address):
    try:
        response = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": address, "format": "json", "limit": 1},
            headers={"User-Agent": "Pantry-App/1.0"},
            timeout=10,
        )
        response.raise_for_status()
        result = response.json()
        return (float(result[0]["lat"]), float(result[0]["lon"]), result[0]["display_name"]) if result else None
    except requests.RequestException:
        return None


def find_nearby_supermarkets(latitude, longitude, radius=5000):
    try:
        offset = radius / 111000
        response = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={
                "q": "supermarket",
                "format": "json",
                "limit": 12,
                "bounded": 1,
                "viewbox": f"{longitude-offset},{latitude+offset},{longitude+offset},{latitude-offset}",
            },
            headers={"User-Agent": "Pantry-App/1.0"},
            timeout=15,
        )
        response.raise_for_status()
        return [
            {
                "name": item.get("name") or item.get("display_name", "Supermarkt").split(",")[0],
                "lat": float(item["lat"]),
                "lon": float(item["lon"]),
            }
            for item in response.json()
        ]
    except requests.RequestException:
        return []


def find_location_by_ip():
    try:
        response = requests.get(
            "https://ipapi.co/json/",
            timeout=8,
            headers={"User-Agent": "Pantry-App/1.0"},
        )
        response.raise_for_status()
        data = response.json()
        lat = data.get("latitude")
        lon = data.get("longitude")
        if lat is not None and lon is not None:
            return float(lat), float(lon), data.get("city") or data.get("country_name")
    except requests.RequestException:
        pass
    return None


def lookup_barcode(code):
    try:
        response = requests.get(
            f"https://world.openfoodfacts.org/api/v2/product/{code}.json",
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
        if not data.get("product"):
            return None
        product = data["product"]
        name = product.get("product_name")
        categories = product.get("categories_tags", [])
        ingredients = product.get("ingredients_text")
        nutriments = product.get("nutriments", {})
        return {
            "name": name or code,
            "categories": categories,
            "ingredients": ingredients,
            "brands": product.get("brands"),
            "quantity": product.get("quantity"),
            "image": product.get("image_front_url"),
            "calories": nutriments.get("energy-kcal_100g"),
            "protein": nutriments.get("proteins_100g"),
            "carbs": nutriments.get("carbohydrates_100g"),
            "fat": nutriments.get("fat_100g"),
            "sugar": nutriments.get("sugars_100g"),
            "fiber": nutriments.get("fiber_100g"),
            "salt": nutriments.get("salt_100g"),
        }
    except requests.RequestException:
        return None


@st.cache_resource
def clip_recognizer():
    try:
        from transformers import pipeline
        return pipeline("zero-shot-image-classification", model="openai/clip-vit-base-patch32")
    except Exception as error:
        return {"error": str(error)}


def detect_ingredients(image):
    model = clip_recognizer()
    if isinstance(model, dict):
        st.warning("Bildmodell nicht verfügbar. Bitte Zutaten manuell eingeben.")
        return []
    try:
        result = model(image, candidate_labels=list(CLIP_LABELS))
        return list(dict.fromkeys(
            CLIP_LABELS[item["label"]]
            for item in result[:6]
            if item["score"] >= 0.10 and item["label"] in CLIP_LABELS
        ))
    except Exception as error:
        st.error(f"Bildanalyse fehlgeschlagen: {error}")
        return []


def missing_chefkoch_ingredients(recipe_ingredients, available):
    normalized_available = {item.strip().casefold() for item in available}
    missing = []
    for ingredient in recipe_ingredients:
        name = re.sub(r"\d+(?:[.,]\d+)?", "", ingredient).strip().casefold()
        if any(a in name or name in a for a in normalized_available):
            continue
        missing.append(ingredient)
    return missing


st.set_page_config(
    page_title="Pantry",
    page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else "🥘",
    layout="wide",
)
init_database()

st.markdown("""
<style>
:root {
  --app-bg: #fff;
  --app-text: #000;
  --app-muted: #555;
  --app-surface: #fff;
  --app-border: #ddd;
}
:root[data-theme="dark"] {
  --app-bg: #121212;
  --app-text: #fff;
  --app-muted: #ccc;
  --app-surface: #1e1e1e;
  --app-border: #444;
}
html, body { background: var(--app-bg) !important; }
[data-testid="stAppViewContainer"] { background: var(--app-bg) !important; }
[data-testid="stHeader"] { background: var(--app-bg) !important; }
[data-testid="stSidebar"] { background: var(--app-surface) !important; border-right: 1px solid var(--app-border); }
.block-container { max-width: 1180px !important; padding-top: 1.5rem; }
h1, h2, h3, [data-testid="stMarkdownContainer"] strong { color: var(--app-text) !important; }
label, p, span, caption { color: var(--app-muted) !important; }
.hero { padding: 22px 0 14px; }
.hero h1 { font-size: 42px; letter-spacing: -1.5px; margin: 0; }
.hero p { font-size: 16px; margin-top: 8px; }
.recipe-card { background: var(--app-surface); border: 1px solid var(--app-border); border-radius: 16px; overflow: hidden; height: 100%; }
.recipe-cover { height: 132px; display: flex; align-items: center; justify-content: center; font-size: 58px; }
.recipe-body { padding: 14px; }
.recipe-name { color: var(--app-text); font-size: 17px; font-weight: 800; }
.recipe-meta { color: var(--app-muted); font-size: 12px; margin-top: 8px; }
.match { display: inline-block; background: var(--app-border); color: var(--app-text); border-radius: 12px; padding: 5px 9px; font-size: 11px; font-weight: 800; }
.sidebar-title { font-size: 18px; font-weight: 800; color: var(--app-text); }
.stTextInput input, .stSelectbox [data-baseweb="select"] > div { background: var(--app-surface) !important; color: var(--app-text) !important; border-radius: 10px !important; }
.stButton > button { border-radius: 10px; min-height: 42px; }
[data-testid="stButton"] button[kind="primary"] { background: #365641; border: #365641; }
[data-testid="stButton"] button[kind="primary"] * { color: #fff !important; }
</style>
""", unsafe_allow_html=True)

theme_sync_html = """
<script>
const topDocument = window.top.document;
const topWindow = window.top;

function syncTheme() {
  const appContainer = topDocument.querySelector('[data-testid="stAppViewContainer"]');
  const colorScheme = appContainer
    ? topWindow.getComputedStyle(appContainer).colorScheme
    : topWindow.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
  topDocument.documentElement.setAttribute(
    "data-theme",
    colorScheme === "dark" ? "dark" : "light"
  );
}

syncTheme();
new MutationObserver(syncTheme).observe(topDocument.documentElement, {
  attributes: true,
  attributeFilter: ["style", "class"],
  subtree: true,
});
topWindow.matchMedia("(prefers-color-scheme: dark)").addEventListener(
  "change",
  syncTheme
);
setInterval(syncTheme, 500);
</script>
"""
components.html(theme_sync_html, height=0)

st.session_state.setdefault("ingredients", [])
st.session_state.setdefault("favorites", [])
st.session_state.setdefault("shopping", [])
st.session_state.setdefault("detected", [])
st.session_state.setdefault("language_name", "Deutsch")
st.session_state.setdefault("camera_open", False)
st.session_state.setdefault("image_source", "Galerie")
st.session_state.setdefault("selected_recipe", None)


def add_ingredient_from_text():
    text = st.session_state.get("ingredient_text", "")
    values = [value.strip() for value in re.split(r"[,;]", text) if value.strip()]
    for value in values:
        if value not in st.session_state["ingredients"]:
            st.session_state["ingredients"].append(value)
    st.session_state["ingredient_text"] = ""


top_left, top_right = st.columns([5, 2])
with top_left:
    if (
        FRIDGE_PATH.exists()
        and LOGO_TEXT_PATH.exists()
        and LOGO_TEXT_BLACK_PATH.exists()
    ):
        fridge_logo = b64encode(FRIDGE_PATH.read_bytes()).decode("ascii")
        white_text_logo = b64encode(LOGO_TEXT_PATH.read_bytes()).decode("ascii")
        black_text_logo = b64encode(LOGO_TEXT_BLACK_PATH.read_bytes()).decode("ascii")
        components.html(
            f"""
            <div id="pantry-logo" style="position:relative; width:180px; height:180px;">
              <img alt="" src="data:image/png;base64,{fridge_logo}"
                   style="position:absolute; inset:0; width:100%; height:100%;">
              <img id="pantry-logo-text" alt="Pantry"
                   src="data:image/png;base64,{white_text_logo}"
                   style="position:absolute; inset:0; width:100%; height:100%;">
            </div>
            <script>
            const logoText = document.getElementById("pantry-logo-text");
            const whiteTextLogo = "data:image/png;base64,{white_text_logo}";
            const blackTextLogo = "data:image/png;base64,{black_text_logo}";

            function updateLogo() {{
              const appContainer = window.top.document.querySelector(
                '[data-testid="stAppViewContainer"]'
              );
              const background = appContainer
                ? window.top.getComputedStyle(appContainer).backgroundColor
                : "";
              const channels = background.match(/\\d+/g);
              const brightness = channels && channels.length >= 3
                ? (Number(channels[0]) * 299
                   + Number(channels[1]) * 587
                   + Number(channels[2]) * 114) / 1000
                : window.top.document.documentElement.getAttribute("data-theme") === "dark"
                  ? 0
                  : 255;
              logoText.src = brightness < 128 ? whiteTextLogo : blackTextLogo;
            }}

            updateLogo();
            new MutationObserver(updateLogo).observe(
              window.top.document.documentElement,
              {{
                attributes: true,
                attributeFilter: ["data-theme", "style", "class"],
                subtree: true,
              }}
            );
            setInterval(updateLogo, 500);
            </script>
            """,
            height=180,
        )
    else:
        st.markdown('<div class="hero"><h1>🥬 Pantry</h1></div>', unsafe_allow_html=True)
with top_right:
    selected_language = st.selectbox("🌐 " + TRANSLATIONS[st.session_state["language_name"] and "de"]["language"],
                                     list(LANGUAGES), index=list(LANGUAGES).index(st.session_state["language_name"]))
    if selected_language != st.session_state["language_name"]:
        st.session_state["language_name"] = selected_language
        st.rerun()

language_code = LANGUAGES[st.session_state["language_name"]]
t = TRANSLATIONS[language_code]

left, right = st.columns([3.4, 1], gap="large")

with left:
    st.markdown(f'<div class="hero"><h1>{t["title"]}</h1><p>{t["subtitle"]}</p></div>', unsafe_allow_html=True)

    st.text_input(
        t["add"],
        placeholder=t["placeholder"],
        label_visibility="visible",
        key="ingredient_text",
        on_change=add_ingredient_from_text,
    )
    add_col, scan_col = st.columns([1, 1])
    with add_col:
        st.button(
            "＋ " + t["add"],
            use_container_width=True,
            on_click=add_ingredient_from_text,
        )
    with scan_col:
        st.markdown("#### 📷 Bild hinzufügen")
        image_source = st.selectbox(
            "Quelle auswählen",
            ["Galerie", "Dateien", "Kamera"],
            index=["Galerie", "Dateien", "Kamera"].index(
                st.session_state["image_source"]
            ),
        )
        if image_source != st.session_state["image_source"]:
            st.session_state["image_source"] = image_source
            st.session_state["camera_open"] = image_source == "Kamera"
            st.rerun()

        if image_source == "Kamera":
            st.session_state["camera_open"] = True
            camera_mode = st.radio(
                "Kamera-Modus",
                ["Produktfoto", "Barcode"],
                horizontal=True,
            )
            camera_image = st.camera_input(
                "Live-Kamera",
                help="Die Kamera wird erst nach deiner Freigabe aktiviert.",
            )
            if camera_image:
                camera_photo = Image.open(camera_image).convert("RGB")
                st.image(camera_photo, use_container_width=True)

                if camera_mode == "Produktfoto":
                    if st.button("Produkte erkennen", use_container_width=True):
                        with st.spinner("Produkte werden erkannt..."):
                            found = detect_ingredients(camera_photo)
                        for value in found:
                            if value not in st.session_state["ingredients"]:
                                st.session_state["ingredients"].append(value)
                        if found:
                            st.success(", ".join(found))
                        else:
                            st.info("Keine Produkte konnten sicher erkannt werden.")
                else:
                    if st.button("Barcode scannen", use_container_width=True):
                        barcodes = zxingcpp.read_barcodes(np.asarray(camera_photo))
                        if not barcodes:
                            st.warning("Kein Barcode gefunden.")
                        else:
                            code = barcodes[0].text
                            product = lookup_barcode(code)
                            if not product:
                                st.error(f"{t['barcode_error']} (Code: {code})")
                            else:
                                if product["image"]:
                                    st.image(product["image"], width=220)
                                st.markdown(f"### {product['name']}")
                                if product["brands"]:
                                    st.caption(f"Marke: {product['brands']}")
                                if product["quantity"]:
                                    st.caption(f"Menge: {product['quantity']}")
                                if product["ingredients"]:
                                    st.write("**Zutaten:** " + product["ingredients"])
                                macro_values = []
                                for label, key, unit in [
                                    ("Kalorien", "calories", "kcal / 100 g"),
                                    ("Protein", "protein", "g / 100 g"),
                                    ("Kohlenhydrate", "carbs", "g / 100 g"),
                                    ("Fett", "fat", "g / 100 g"),
                                    ("Zucker", "sugar", "g / 100 g"),
                                ]:
                                    if product.get(key) is not None:
                                        macro_values.append(f"{label}: {product[key]} {unit}")
                                if macro_values:
                                    st.info(" · ".join(macro_values))
                                if product["name"] not in st.session_state["ingredients"]:
                                    st.session_state["ingredients"].append(product["name"])
        else:
            label = "Foto aus Galerie wählen" if image_source == "Galerie" else "Datei auswählen"
            uploaded = st.file_uploader(
                label,
                type=["jpg", "jpeg", "png", "webp"],
                accept_multiple_files=False,
                help=t["upload_help"],
            )
            if uploaded:
                image = Image.open(uploaded).convert("RGB")
                st.image(image, use_container_width=True)
                if st.button(t["scan"], use_container_width=True):
                    with st.spinner("..."):
                        found = detect_ingredients(image)
                    for value in found:
                        if value not in st.session_state["ingredients"]:
                            st.session_state["ingredients"].append(value)
                    if found:
                        st.success(", ".join(found))

    barcode = st.text_input(t["barcode"], placeholder=t["barcode_placeholder"])
    if barcode:
        if st.button(t["barcode"]):
            product = lookup_barcode(barcode.strip())
            if product:
                st.markdown(f"### {product['name']}")
                if product["brands"]:
                    st.caption(f"Marke: {product['brands']}")
                if product["quantity"]:
                    st.caption(f"Menge: {product['quantity']}")
                if product["ingredients"]:
                    st.write("**Zutaten:** " + product["ingredients"])
                macro_values = []
                for label, key, unit in [
                    ("Kalorien", "calories", "kcal / 100 g"),
                    ("Protein", "protein", "g / 100 g"),
                    ("Kohlenhydrate", "carbs", "g / 100 g"),
                    ("Fett", "fat", "g / 100 g"),
                    ("Zucker", "sugar", "g / 100 g"),
                ]:
                    if product.get(key) is not None:
                        macro_values.append(f"{label}: {product[key]} {unit}")
                if macro_values:
                    st.info(" · ".join(macro_values))
                if product["name"] not in st.session_state["ingredients"]:
                    st.session_state["ingredients"].append(product["name"])
            else:
                st.error(t["barcode_error"])

    if st.session_state["ingredients"]:
        ingredient_columns = st.columns(
            min(3, len(st.session_state["ingredients"]))
        )
        for index, item in enumerate(st.session_state["ingredients"]):
            with ingredient_columns[index % len(ingredient_columns)]:
                item_col, remove_col = st.columns([4, 1])
                with item_col:
                    st.markdown(
                        f'<span style="display:inline-block;background:#e7ebdd;'
                        f'color:#4a604b;border-radius:16px;padding:7px 12px;'
                        f'margin:3px;font-weight:700">{item}</span>',
                        unsafe_allow_html=True,
                    )
                with remove_col:
                    if st.button(
                        "×",
                        key=f"remove-ingredient-{index}-{item}",
                        help=f"{item} entfernen",
                    ):
                        st.session_state["ingredients"].pop(index)
                        st.rerun()

    allergies = st.text_input(t["allergy"], placeholder=t["allergy_placeholder"])
    filter_one, filter_two = st.columns(2)
    with filter_one:
        time_category = st.selectbox(t["time"], ["", "kurz", "mittel", "lang"], format_func=lambda x: {"": "—", "kurz": "≤ 30 min", "mittel": "30–45 min", "lang": "≥ 45 min"}[x])
    with filter_two:
        cooking_style = st.selectbox(t["style"], ["", "vegetarisch", "vegan", "fleisch", "schnell", "gesund"])

    if st.button("⌕ " + t["find"], type="primary", use_container_width=True):
        st.session_state["search_requested"] = True

    if st.session_state.get("search_requested"):
        if not st.session_state["ingredients"]:
            st.warning(t["no_ingredients"])
        else:
            allergy_list = [item.strip() for item in allergies.split(",") if item.strip()]
            try:
                german_ingredients = translate_ingredients_to_german(
                    st.session_state["ingredients"], language_code
                )
                ingredient_translation_error = None
            except Exception:
                german_ingredients = st.session_state["ingredients"]
                ingredient_translation_error = True
            if ingredient_translation_error:
                st.warning(
                    "Zutatenübersetzung ist gerade nicht erreichbar. "
                    "Die Eingabe wird unverändert verwendet."
                )

            recipes = find_recipes(
                german_ingredients,
                allergies=allergy_list,
                time_category=time_category,
                cooking_style=cooking_style,
            )
            localized_recipes = []
            translation_error = None
            for recipe in recipes:
                try:
                    localized_recipes.append(translate_recipe(recipe, language_code))
                except Exception as error:
                    translation_error = error
                    localized_recipes.append({**recipe, "_source_name": recipe["name"]})
            if translation_error:
                st.warning(
                    "Rezeptübersetzung ist gerade nicht erreichbar. "
                    "Die deutschen Texte werden angezeigt."
                )
            recipes = localized_recipes
            log_chat({"zutaten": st.session_state["ingredients"]}, "user")
            if not recipes:
                st.error(t["no_recipes"])
            else:
                st.markdown(f"### {t['recommended']}")
                st.caption(f"{len(recipes)} {t['recipes']}")
                cols = st.columns(2)
                for index, recipe in enumerate(recipes):
                    with cols[index % 2]:
                        source_name = recipe["_source_name"]
                        is_favorite = source_name in st.session_state["favorites"]
                        recipe_key = re.sub(r"\W+", "-", source_name)
                        cover = "🍅" if "Tomat" in source_name else "🥘"
                        st.markdown(
                            f"""
                            <div class="recipe-card">
                              <div class="recipe-cover" style="background:#f0c29c">{cover}</div>
                              <div class="recipe-body">
                                <span class="match">★ {recipe["zutaten_übereinstimmung"]} von {len(recipe["zutaten"])}</span>
                                <div class="recipe-name" style="margin-top:8px">{recipe["name"]}</div>
                                <div class="recipe-meta">◷ {recipe["zeit"]} &nbsp; ● {CALORIES.get(source_name, 400)} {t["calories"]}</div>
                              </div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                        if st.button(("♥ " if is_favorite else "♡ ") + ("Saved" if is_favorite else t["saved"]),
                                     key=f"fav-{recipe_key}",
                                     use_container_width=True):
                            if is_favorite:
                                st.session_state["favorites"].remove(source_name)
                            else:
                                st.session_state["favorites"].append(source_name)
                            st.rerun()
                        if st.button(t["open"], key=f"open-{recipe_key}", use_container_width=True):
                            st.session_state["selected_recipe"] = source_name
                            st.rerun()
                        if recipe["fehlende_zutaten"]:
                            st.caption(t["missing"] + ": " + ", ".join(recipe["fehlende_zutaten"]))
                            if st.button("＋ " + t["add_missing"],
                                         key=f"missing-{recipe_key}",
                                         use_container_width=True):
                                for item in recipe["fehlende_zutaten"]:
                                    if item not in st.session_state["shopping"]:
                                        st.session_state["shopping"].append(item)
                                st.rerun()
                        else:
                            st.success(t["all_present"])

                selected_recipe = next(
                    (
                        recipe
                        for recipe in recipes
                        if recipe["_source_name"] == st.session_state.get("selected_recipe")
                    ),
                    None,
                )
                if selected_recipe:
                    st.divider()
                    st.markdown(f"### {selected_recipe['name']}")
                    st.write(selected_recipe["beschreibung"])
                    st.caption(
                        f"{selected_recipe['zeit']} · "
                        f"{selected_recipe['schwierigkeit']} · "
                        f"{selected_recipe['kochstil']}"
                    )
                    detail_labels = DETAIL_LABELS[language_code]
                    st.markdown(f"#### {detail_labels['ingredients']}")
                    for ingredient in selected_recipe["zutaten"]:
                        st.write("- " + ingredient)
                    st.markdown(f"#### {detail_labels['preparation']}")
                    for step_number, step in enumerate(selected_recipe["schritte"], 1):
                        st.markdown(f"**{step_number}.** {step}")
                    if st.button(detail_labels["back"], use_container_width=True):
                        st.session_state["selected_recipe"] = None
                        st.rerun()

                path = export_recipes(recipes, st.session_state["ingredients"])
                st.download_button(t["export"], path.read_text(encoding="utf-8"),
                                   file_name="pantry_recipes.txt")

            # Chefkoch-Erweiterung: bleibt optional und verändert die lokale Suche nicht.
            st.divider()
            st.markdown(f"### 🍽️ {t['chefkoch']} – Chefkoch")
            st.caption("Zusätzliche Treffer anhand deiner Kühlschrankzutaten.")
            with st.spinner("Suche passende Chefkoch-Rezepte …"):
                chefkoch_result = find_chefkoch_recipes(
                    german_ingredients, limit=8, searches=3
                )
            if not chefkoch_result.get("available"):
                st.info(chefkoch_result.get("message", "Chefkoch ist gerade nicht erreichbar."))
            elif not chefkoch_result.get("recipes"):
                st.caption(chefkoch_result.get("message") or "Keine passenden Chefkoch-Rezepte gefunden.")
            else:
                for ck_index, ck_recipe in enumerate(chefkoch_result["recipes"], start=1):
                    with st.container(border=True):
                        st.markdown(f"**{ck_index}. {ck_recipe['name']}**")
                        st.caption(
                            f"{ck_recipe['zutaten_übereinstimmung']} passende Zutaten · "
                            f"{ck_recipe['trefferquote']} % Trefferquote"
                        )
                        if ck_recipe.get("matched_ingredients"):
                            st.write("**Vorhanden:** " + ", ".join(ck_recipe["matched_ingredients"]))
                        if ck_recipe.get("fehlende_zutaten"):
                            st.write("**Fehlt:** " + ", ".join(ck_recipe["fehlende_zutaten"]))
                            if st.button("＋ Fehlende Zutaten zur Einkaufsliste", key=f"ck-missing-{ck_index}"):
                                for item in ck_recipe["fehlende_zutaten"]:
                                    clean_item = re.sub(r"^\s*\d+(?:[.,]\d+)?\s*", "", item).strip()
                                    if clean_item and clean_item not in st.session_state["shopping"]:
                                        st.session_state["shopping"].append(clean_item)
                                st.rerun()
                        st.link_button("Rezept auf Chefkoch ansehen", ck_recipe["url"])

with right:
    st.markdown(f'<span class="sidebar-title">🛒 {t["shopping"]}</span>', unsafe_allow_html=True)
    if not st.session_state["shopping"]:
        st.caption(t["list_empty"])
    else:
        remaining = []
        for item in st.session_state["shopping"]:
            checked = st.checkbox(item, key=f"shop-{item}", value=False)
            if not checked:
                remaining.append(item)
        if st.button(t["clear"], use_container_width=True):
            st.session_state["shopping"] = []
            st.rerun()
        st.session_state["shopping"] = remaining

    st.divider()
    st.markdown(f"### {t['location']}")
    st.caption(t["location_caption"])
    manual_address = st.text_input(t["address"], placeholder=t["address_placeholder"])
    if st.button(t["use_address"], use_container_width=True) and manual_address.strip():
        geocoded = geocode_address(manual_address)
        if geocoded:
            st.query_params["lat"] = str(geocoded[0])
            st.query_params["lon"] = str(geocoded[1])
            st.rerun()
        else:
            st.error(t["address_error"])

    location_label = t["use_location"]
    st.markdown(
        """
        <style>
        #location-status { font-size: 0.82rem; color: #60685e; }
        </style>
        """,
        unsafe_allow_html=True,
    )
    geolocation_html = f"""
      <button id="location-button" style="
        width:100%; min-height:42px; border:1px solid #dfe3d7;
        border-radius:10px; background:#fff; color:#365641;
        font-weight:700; cursor:pointer">
        📍 {location_label}
      </button>
      <script>
      const statusText = document.createElement("div");
      statusText.id = "location-status";
      statusText.style.marginTop = "8px";
      statusText.style.color = "#60685e";
      document.body.appendChild(statusText);

      function setLocation(latitude, longitude) {{
        const url = new URL(window.top.location.href);
        url.searchParams.set("lat", String(latitude));
        url.searchParams.set("lon", String(longitude));
        url.searchParams.set("location_source", "browser");
        window.top.location.replace(url.toString());
      }}

      function reportLocationError(errorCode) {{
        const url = new URL(window.top.location.href);
        url.searchParams.delete("lat");
        url.searchParams.delete("lon");
        url.searchParams.set("location_error", String(errorCode));
        url.searchParams.set("location_source", "browser");
        window.top.location.replace(url.toString());
      }}

      function requestLocation() {{
        if (!window.top.navigator.geolocation) {{
          statusText.textContent = "Dieser Browser unterstützt keine Standortabfrage.";
          return;
        }}
        statusText.textContent = "Standort wird angefragt...";
        window.top.navigator.geolocation.getCurrentPosition(
          position => setLocation(
            position.coords.latitude,
            position.coords.longitude
          ),
          error => {{
            if (error.code === 1) {{
              statusText.textContent = "Standortzugriff wurde abgelehnt. Es wird eine ungefähre Position aus der IP-Adresse verwendet.";
              reportLocationError("denied");
            }} else if (error.code === 2) {{
              statusText.textContent = "Der Standort konnte nicht ermittelt werden. Es wird eine ungefähre Position aus der IP-Adresse verwendet.";
              reportLocationError("unavailable");
            }} else {{
              statusText.textContent = "Die Standortabfrage wurde zeitlich abgebrochen. Es wird eine ungefähre Position aus der IP-Adresse verwendet.";
              reportLocationError("timeout");
            }}
          }},
          {{
            enableHighAccuracy: true,
            timeout: 15000,
            maximumAge: 30000
          }}
        );
      }}

      document.getElementById("location-button").addEventListener("click", requestLocation);
      </script>
    """
    components.html(geolocation_html, height=78)

location_error = st.query_params.get("location_error")
location_source = st.query_params.get("location_source")
if location_error and not st.query_params.get("lat"):
    ip_location = find_location_by_ip()
    if ip_location:
        st.query_params.clear()
        st.query_params["lat"] = str(ip_location[0])
        st.query_params["lon"] = str(ip_location[1])
        st.query_params["location_source"] = "ip"
        st.rerun()
    else:
        st.warning(
            "Der Standort konnte nicht ermittelt werden. "
            "Bitte gib eine Adresse ein."
        )

latitude = st.query_params.get("lat")
longitude = st.query_params.get("lon")
if latitude and longitude:
    st.divider()
    st.markdown(f"### 🛒 {t['location']}")
    if location_source == "ip":
        st.caption(
            "Ungefähre Position über die IP-Adresse. "
            "Für eine genauere Suche eine Adresse eingeben."
        )
    user_lat = float(latitude)
    user_lon = float(longitude)
    supermarkets = find_nearby_supermarkets(user_lat, user_lon)
    if supermarkets:
        def distance_km(market):
            earth_radius = 6371
            lat1 = math.radians(user_lat)
            lat2 = math.radians(market["lat"])
            delta_lat = math.radians(market["lat"] - user_lat)
            delta_lon = math.radians(market["lon"] - user_lon)
            value = (
                math.sin(delta_lat / 2) ** 2
                + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
            )
            return 2 * earth_radius * math.asin(math.sqrt(value))

        supermarkets = sorted(supermarkets, key=distance_km)
        market_points = [
            {
                "name": market["name"],
                "lat": market["lat"],
                "lon": market["lon"],
                "distance": distance_km(market),
                "market_key": f"{market['lat']},{market['lon']}",
            }
            for market in supermarkets
        ]
        current_point = [{
            "name": "Mein Standort",
            "lat": user_lat,
            "lon": user_lon,
            "distance": 0,
        }]
        selected_market_key = st.session_state.get("selected_supermarket_key")
        selected_points = [
            point
            for point in market_points
            if point["market_key"] == selected_market_key
        ]
        max_distance = max(point["distance"] for point in market_points)
        zoom = max(10, min(14, 14 - math.log2(max(1, max_distance))))

        map_event = st.pydeck_chart(
            pdk.Deck(
                map_style="https://basemaps.cartocdn.com/gl/voyager-gl-style/style.json",
                initial_view_state=pdk.ViewState(
                    latitude=user_lat,
                    longitude=user_lon,
                    zoom=zoom,
                    pitch=0,
                    bearing=0,
                ),
                layers=[
                    pdk.Layer(
                        "ScatterplotLayer",
                        id="supermarket-markers",
                        data=market_points,
                        get_position="[lon, lat]",
                        get_radius=120,
                        get_fill_color="[54,86,65,220]",
                        get_line_color="[255,255,255,255]",
                        line_width_min_pixels=2,
                        pickable=True,
                    ),
                    pdk.Layer(
                        "ScatterplotLayer",
                        id="current-location",
                        data=current_point,
                        get_position="[lon, lat]",
                        get_radius=170,
                        get_fill_color="[40,120,220,235]",
                        get_line_color="[255,255,255,255]",
                        line_width_min_pixels=3,
                        pickable=False,
                    ),
                    pdk.Layer(
                        "ScatterplotLayer",
                        id="selected-supermarket",
                        data=selected_points,
                        get_position="[lon, lat]",
                        get_radius=210,
                        get_fill_color="[225,90,45,255]",
                        get_line_color="[255,255,255,255]",
                        line_width_min_pixels=3,
                        pickable=False,
                    ),
                ],
                tooltip={"text": "{name}\n{distance:.1f} km"},
            ),
            on_select="rerun",
            selection_mode="single-object",
            key="supermarket-map",
            alt="Karte mit deinem Standort und Supermärkten in der Nähe",
            width="stretch",
            height=420,
        )
        selection_objects = map_event.selection.objects
        selected_objects = selection_objects.get("supermarket-markers", [])
        if selected_objects:
            selected_key = selected_objects[0].get("market_key")
            if selected_key and selected_key != selected_market_key:
                st.session_state["selected_supermarket_key"] = selected_key
                st.rerun()

        st.markdown(
            "<span style='color:#2878dc'>● Standort</span> &nbsp;&nbsp;"
            "<span style='color:#365641'>● Supermarkt</span> &nbsp;&nbsp;"
            "<span style='color:#e15a2d'>● Ausgewählt</span>",
            unsafe_allow_html=True,
        )
        st.caption(
            "Klicke auf einen Supermarkt-Marker, um ihn auszuwählen. "
            "Die Wegführung öffnet sich über die Buttons unten."
        )

        selected_market = next(
            (
                market
                for market in supermarkets
                if f"{market['lat']},{market['lon']}" == selected_market_key
            ),
            None,
        )
        if selected_market:
            selected_google_url = (
                "https://www.google.com/maps/dir/?api=1"
                f"&destination={selected_market['lat']},{selected_market['lon']}"
                "&travelmode=driving"
            )
            selected_apple_url = (
                "http://maps.apple.com/?daddr="
                f"{selected_market['lat']},{selected_market['lon']}&dirflg=d"
            )
            st.markdown(
                f"**Ausgewählt:** {selected_market['name']} "
                f"· {distance_km(selected_market):.1f} km"
            )
            selected_google_col, selected_apple_col = st.columns(2)
            with selected_google_col:
                st.link_button(
                    "Google Maps", selected_google_url, use_container_width=True
                )
            with selected_apple_col:
                st.link_button(
                    "Apple Maps", selected_apple_url, use_container_width=True
                )

        for market in supermarkets:
            google_url = (
                "https://www.google.com/maps/dir/?api=1"
                f"&destination={market['lat']},{market['lon']}"
                f"&travelmode=driving"
            )
            apple_url = (
                "http://maps.apple.com/?daddr="
                f"{market['lat']},{market['lon']}&dirflg=d"
            )
            market_col, google_col, apple_col = st.columns([3, 1.2, 1.2])
            with market_col:
                st.markdown(
                    f"**{market['name']}** · {distance_km(market):.1f} km"
                )
            with google_col:
                st.link_button("Google Maps", google_url, use_container_width=True)
            with apple_col:
                st.link_button("Apple Maps", apple_url, use_container_width=True)
    else:
        st.info(t["no_markets"])
