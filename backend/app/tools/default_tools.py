from backend.app.tools.tool_registry import ToolRegistry
from backend.app.tools.factory_tools import (
    csv_lookup,
    calculator,
    current_date,
    weather_lookup
)


def create_default_registry() -> ToolRegistry:
    registry = ToolRegistry()

    registry.register(
        "csv_lookup",
        "Searches CSV files using a specified column and value.",
        csv_lookup
    )

    registry.register(
        "calculator",
        "Performs basic mathematical calculations.",
        calculator
    )

    registry.register(
        "current_date",
        "Returns the current date.",
        current_date
    )

    registry.register(
        "weather_lookup",
        "Retrieves current weather using latitude and longitude through the Open-Meteo public API.",
        weather_lookup
    )

    return registry