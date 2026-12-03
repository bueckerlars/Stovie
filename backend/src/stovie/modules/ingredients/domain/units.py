"""Unit alias table: lowercase alias -> canonical label (German first, English aliases)."""

_GROUPS: dict[str, str] = {
    "g": "g gr gramm gram grams",
    "kg": "kg kilo kilogramm kilogram kilograms",
    "mg": "mg milligramm",
    "ml": "ml milliliter milliliters millilitre millilitres",
    "l": "l liter litre liters litres",
    "dl": "dl deziliter",
    "cl": "cl zentiliter",
    "EL": "el esslöffel essl tbsp tbs tablespoon tablespoons",
    "TL": "tl teelöffel teel tsp teaspoon teaspoons",
    "Prise": "prise prisen pinch pinches",
    "Bund": "bund bunch bunches",
    "Stück": "stück stücke stk stk. piece pieces pc pcs",
    "Dose": "dose dosen can cans tin tins",
    "Packung": "pck pkg pkt packung packungen päckchen pack package packet",
    "Tasse": "tasse tassen",
    "cup": "cup cups",
    "Zehe": "zehe zehen clove cloves",
    "Scheibe": "scheibe scheiben slice slices",
    "Becher": "becher",
    "Schuss": "schuss",
    "Würfel": "würfel würfeln",
    "Handvoll": "handvoll handful",
    "Zweig": "zweig zweige sprig sprigs",
    "Stange": "stange stangen stalk stalks",
    "Glas": "glas gläser jar jars",
    "oz": "oz ounce ounces",
    "lb": "lb lbs pound pounds",
}

UNITS: dict[str, str] = {alias: canon for canon, aliases in _GROUPS.items() for alias in aliases.split()}
