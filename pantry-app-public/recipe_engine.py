import json
import sqlite3
from datetime import datetime
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "rezepte.db"
CHAT_LOG_PATH = BASE_DIR / "chat_log.json"
EXPORT_PATH = BASE_DIR / "rezepte_export.txt"


RECIPE_DATABASE = {
    "Spaghetti Bolognese": {
        "zutaten": ["Spaghetti", "Hackfleisch", "Tomaten", "Zwiebel", "Knoblauch", "Paprika"],
        "zeit": "30min", "kochstil": "fleisch", "schwierigkeit": "mittel",
        "beschreibung": "Klassisches italienisches Gericht mit frischer Tomatensoße.",
        "schritte": [
            "Spaghetti nach Packungsangabe in Salzwasser kochen.",
            "Zwiebel, Knoblauch und Paprika klein schneiden.",
            "Hackfleisch mit dem Gemüse anbraten, Tomaten hinzufügen und 10 Minuten köcheln lassen.",
            "Spaghetti abgießen, mit der Soße vermengen und sofort servieren.",
        ],
    },
    "Gemüsepfanne": {
        "zutaten": ["Zucchini", "Paprika", "Zwiebel", "Knoblauch", "Pilze", "Olivenöl"],
        "zeit": "20min", "kochstil": "vegan", "schwierigkeit": "leicht",
        "beschreibung": "Gesundes und schnelles Gericht mit saisonalem Gemüse.",
        "schritte": [
            "Zucchini, Paprika, Zwiebel und Pilze in Streifen schneiden.",
            "Olivenöl in einer Pfanne erhitzen und das Gemüse bei mittlerer Hitze anbraten.",
            "Knoblauch hinzufügen und alles weitere 5–8 Minuten garen.",
            "Mit Salz und Pfeffer würzen und heiß servieren.",
        ],
    },
    "Omelett": {
        "zutaten": ["Eier", "Milch", "Salz", "Pfeffer", "Zwiebel", "Paprika"],
        "zeit": "10min", "kochstil": "vegetarisch", "schwierigkeit": "leicht",
        "beschreibung": "Schnelles Frühstück oder Abendessen mit frischem Gemüse.",
        "schritte": [
            "Eier, Milch, Salz und Pfeffer kräftig verrühren.",
            "Zwiebel und Paprika klein schneiden und in einer Pfanne anbraten.",
            "Eimasse darübergeben und bei mittlerer Hitze stocken lassen.",
            "Omelett vorsichtig wenden oder zusammenklappen und servieren.",
        ],
    },
    "Kartoffelsalat": {
        "zutaten": ["Kartoffeln", "Zwiebel", "Essig", "Öl", "Salz", "Pfeffer"],
        "zeit": "45min", "kochstil": "vegetarisch", "schwierigkeit": "mittel",
        "beschreibung": "Traditioneller deutscher Kartoffelsalat mit würziger Soße.",
        "schritte": [
            "Kartoffeln in Salzwasser gar kochen, abgießen und etwas abkühlen lassen.",
            "Kartoffeln schälen und in Scheiben schneiden.",
            "Zwiebel fein würfeln und mit Essig, Öl, Salz und Pfeffer vermengen.",
            "Soße über die warmen Kartoffeln geben, gut mischen und ziehen lassen.",
        ],
    },
    "Tomatensuppe": {
        "zutaten": ["Tomaten", "Zwiebel", "Knoblauch", "Gemüsebrühe", "Olivenöl"],
        "zeit": "30min", "kochstil": "vegan", "schwierigkeit": "leicht",
        "beschreibung": "Würzige Tomatensuppe mit einfacher Zubereitung.",
        "schritte": [
            "Zwiebel und Knoblauch fein würfeln.",
            "Beides im Olivenöl glasig dünsten.",
            "Tomaten und Gemüsebrühe hinzufügen und 15 Minuten köcheln lassen.",
            "Suppe pürieren, abschmecken und heiß servieren.",
        ],
    },
    "Nudelauflauf": {
        "zutaten": ["Nudeln", "Milch", "Käse", "Ei", "Zwiebel", "Tomaten"],
        "zeit": "45min", "kochstil": "vegetarisch", "schwierigkeit": "mittel",
        "beschreibung": "Herzhafter Auflauf mit Käse und Tomaten.",
        "schritte": [
            "Nudeln in Salzwasser bissfest kochen und abgießen.",
            "Zwiebel würfeln, Tomaten schneiden und beides mit den Nudeln mischen.",
            "Milch, Ei und Käse verrühren, über die Nudeln geben und gut vermengen.",
            "In eine Auflaufform geben und bei 180 °C etwa 25 Minuten backen.",
        ],
    },
    "Linsen-Curry": {
        "zutaten": ["Linsen", "Kokosmilch", "Tomaten", "Zwiebel", "Knoblauch", "Currypulver"],
        "zeit": "35min", "kochstil": "vegan", "schwierigkeit": "mittel",
        "beschreibung": "Sattes Curry mit Linsen und Kokosmilch.",
        "schritte": [
            "Zwiebel und Knoblauch fein schneiden.",
            "Beides mit Currypulver in einem Topf kurz anrösten.",
            "Linsen, Tomaten und Kokosmilch hinzufügen.",
            "Alles 20–25 Minuten köcheln lassen, bis die Linsen weich sind.",
        ],
    },
    "Hähnchenbrust mit Reis": {
        "zutaten": ["Hähnchen", "Reis", "Paprika", "Zwiebel", "Olivenöl", "Paprikapulver"],
        "zeit": "40min", "kochstil": "fleisch", "schwierigkeit": "mittel",
        "beschreibung": "Saftige Hähnchenbrust mit würzigem Paprikareis.",
        "schritte": [
            "Reis nach Packungsangabe kochen.",
            "Hähnchen würfeln und mit Paprikapulver würzen.",
            "Zwiebel und Paprika in Olivenöl anbraten, das Hähnchen hinzufügen und garen.",
            "Reis unterheben und alles gemeinsam heiß servieren.",
        ],
    },
    "Avocado-Toast": {
        "zutaten": ["Brot", "Avocado", "Zitrone", "Salz", "Pfeffer"],
        "zeit": "10min", "kochstil": "vegan", "schwierigkeit": "leicht",
        "beschreibung": "Schneller Toast mit Avocado und Zitrone.",
        "schritte": [
            "Brot goldbraun toasten.",
            "Avocado halbieren, das Fruchtfleisch herauslösen und mit Zitronensaft zerdrücken.",
            "Avocadocreme mit Salz und Pfeffer würzen.",
            "Creme auf den Toast streichen und sofort servieren.",
        ],
    },
    "Pancakes": {
        "zutaten": ["Mehl", "Milch", "Eier", "Zucker", "Backpulver", "Butter"],
        "zeit": "20min", "kochstil": "vegetarisch", "schwierigkeit": "leicht",
        "beschreibung": "Fluffige Pfannkuchen für ein süßes Frühstück.",
        "schritte": [
            "Mehl, Milch, Eier, Zucker und Backpulver zu einem glatten Teig verrühren.",
            "Eine Pfanne leicht mit Butter ausfetten und erhitzen.",
            "Jeweils eine Kelle Teig in die Pfanne geben und von jeder Seite goldbraun backen.",
            "Pancakes warm servieren.",
        ],
    },
    "Ofengemüse": {
        "zutaten": ["Kartoffeln", "Zucchini", "Paprika", "Zwiebel", "Olivenöl", "Rosmarin"],
        "zeit": "45min", "kochstil": "vegan", "schwierigkeit": "leicht",
        "beschreibung": "Buntes Ofengemüse mit Rosmarin.",
        "schritte": [
            "Kartoffeln, Zucchini, Paprika und Zwiebel in gleich große Stücke schneiden.",
            "Gemüse mit Olivenöl, Rosmarin, Salz und Pfeffer vermengen.",
            "Auf einem Blech verteilen und bei 200 °C etwa 35 Minuten backen.",
            "Zwischendurch einmal wenden und heiß servieren.",
        ],
    },
    "Gurkensalat": {
        "zutaten": ["Gurke", "Essig", "Öl", "Zwiebel", "Salz", "Pfeffer"],
        "zeit": "15min", "kochstil": "vegan", "schwierigkeit": "leicht",
        "beschreibung": "Frischer, schneller Gurkensalat.",
        "schritte": [
            "Gurke dünn hobeln oder in Scheiben schneiden.",
            "Zwiebel fein würfeln.",
            "Essig, Öl, Salz und Pfeffer zu einer Soße verrühren.",
            "Soße über Gurke und Zwiebel geben und gut vermengen.",
        ],
    },
}


def normalize(value):
    return value.strip().casefold()


def init_database(db_path=DB_PATH):
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS recipes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                ingredients TEXT NOT NULL,
                time_minutes INTEGER NOT NULL,
                cooking_style TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                description TEXT NOT NULL,
                instructions TEXT NOT NULL DEFAULT '[]'
            )
        """)
        columns = {
            row[1] for row in connection.execute("PRAGMA table_info(recipes)").fetchall()
        }
        if "instructions" not in columns:
            connection.execute(
                "ALTER TABLE recipes ADD COLUMN instructions TEXT NOT NULL DEFAULT '[]'"
            )
        for name, recipe in RECIPE_DATABASE.items():
            time_minutes = int(recipe["zeit"].replace("min", "").strip())
            connection.execute(
                """
                INSERT INTO recipes
                    (name, ingredients, time_minutes, cooking_style, difficulty, description, instructions)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET
                    ingredients=excluded.ingredients,
                    time_minutes=excluded.time_minutes,
                    cooking_style=excluded.cooking_style,
                    difficulty=excluded.difficulty,
                    description=excluded.description,
                    instructions=excluded.instructions
                """,
                (
                    name,
                    json.dumps(recipe["zutaten"], ensure_ascii=False),
                    time_minutes,
                    recipe["kochstil"],
                    recipe["schwierigkeit"],
                    recipe["beschreibung"],
                    json.dumps(recipe["schritte"], ensure_ascii=False),
                ),
            )
        connection.commit()


def load_recipes(db_path=DB_PATH):
    init_database(db_path)
    with sqlite3.connect(db_path) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """SELECT name, ingredients, time_minutes, cooking_style, difficulty,
                      description, instructions FROM recipes"""
        ).fetchall()
    return [
        {
            "name": row["name"],
            "zutaten": json.loads(row["ingredients"]),
            "zeit": f'{row["time_minutes"]}min',
            "kochstil": row["cooking_style"],
            "schwierigkeit": row["difficulty"],
            "beschreibung": row["description"],
            "schritte": json.loads(row["instructions"]),
        }
        for row in rows
    ]


def find_recipes(available_ingredients, allergies=None, time_category="", cooking_style="", limit=3,
                 db_path=DB_PATH):
    available = {normalize(item) for item in available_ingredients if item.strip()}
    allergies = {normalize(item) for item in allergies or [] if item.strip()}
    matches = []

    for recipe in load_recipes(db_path):
        ingredients = {normalize(item) for item in recipe["zutaten"]}
        overlap = len(available & ingredients)
        if overlap == 0:
            continue
        if allergies & ingredients:
            continue

        minutes = int(recipe["zeit"].replace("min", "").strip())
        category = normalize(time_category)
        if category == "kurz" and minutes >= 30:
            continue
        if category == "mittel" and not 30 <= minutes <= 45:
            continue
        if category == "lang" and minutes < 60:
            continue

        style = normalize(cooking_style)
        if style and style not in {"schnell", "gesund"}:
            if normalize(recipe["kochstil"]) != style:
                continue
        elif style == "schnell" and minutes >= 30:
            continue
        elif style == "gesund" and recipe["kochstil"] not in {"vegan", "vegetarisch"}:
            continue

        matches.append({
            **recipe,
            "zutaten_übereinstimmung": overlap,
            "fehlende_zutaten": [
                item for item in recipe["zutaten"] if normalize(item) not in available
            ],
        })

    matches.sort(
        key=lambda item: (-item["zutaten_übereinstimmung"], len(item["fehlende_zutaten"]), item["name"])
    )
    return matches[:limit]


def log_chat(message, role):
    entry = {"timestamp": datetime.now().isoformat(), "role": role, "message": message}
    with CHAT_LOG_PATH.open("a", encoding="utf-8") as file:
        file.write(json.dumps(entry, ensure_ascii=False) + "\n")


def export_recipes(recipes, available_ingredients):
    lines = ["Rezept-Export", "=" * 50]
    available = {normalize(item) for item in available_ingredients}
    for index, recipe in enumerate(recipes, 1):
        lines.extend([
            f"{index}. {recipe['name']}",
            f"   Zeit: {recipe['zeit']}",
            f"   Schwierigkeit: {recipe['schwierigkeit']}",
            f"   Beschreibung: {recipe['beschreibung']}",
        ])
        missing = [item for item in recipe["zutaten"] if normalize(item) not in available]
        if missing:
            lines.append(f"   Fehlende Zutaten: {', '.join(missing)}")
        lines.append("")
    EXPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    return EXPORT_PATH
