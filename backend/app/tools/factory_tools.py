
import ast
import operator
import csv
import json
from datetime import date
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlencode


# --------------------------------------------------
# 1. CSV LOOKUP
# --------------------------------------------------

def csv_lookup(
    file_path: str,
    search_column: str,
    search_value: str
) -> list:

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {file_path}")

    results = []

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames or search_column not in reader.fieldnames:
            raise ValueError(f"Column '{search_column}' not found.")

        for row in reader:
            if row.get(search_column, "").strip().lower() == search_value.strip().lower():
                results.append(row)

    return results


# --------------------------------------------------
# 2. CALCULATOR
# --------------------------------------------------

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def calculator(expression: str):

    if not expression or not expression.strip():
        raise ValueError("Expression cannot be empty.")

    def evaluate(node):

        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value

        if isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](
                evaluate(node.left),
                evaluate(node.right)
            )

        if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](evaluate(node.operand))

        raise ValueError("Unsupported mathematical expression.")

    tree = ast.parse(expression, mode="eval")
    return evaluate(tree.body)


# --------------------------------------------------
# 3. CURRENT DATE
# --------------------------------------------------

def current_date() -> str:
    return date.today().isoformat()


# --------------------------------------------------
# 4. WEATHER LOOKUP - OPEN-METEO API
# --------------------------------------------------

def weather_lookup(latitude: float, longitude: float) -> dict:

    if not -90 <= latitude <= 90:
        raise ValueError("Latitude must be between -90 and 90.")

    if not -180 <= longitude <= 180:
        raise ValueError("Longitude must be between -180 and 180.")

    params = urlencode({
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
        "timezone": "auto"
    })

    url = f"https://api.open-meteo.com/v1/forecast?{params}"

    with urlopen(url, timeout=10) as response:
        data = json.loads(response.read().decode("utf-8"))

    return {
        "location_coordinates": {
            "latitude": latitude,
            "longitude": longitude
        },
        "current_weather": data.get("current", {}),
        "units": data.get("current_units", {})
    }
