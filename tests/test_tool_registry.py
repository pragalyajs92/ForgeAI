
from backend.app.tools.tool_registry import ToolRegistry

from backend.app.tools.basic_tools import (
    text_summarizer,
    word_counter,
    document_search_placeholder
)


# Initialize registry
registry = ToolRegistry()


# Register tools
registry.register(
    name="text_summarizer",
    description="Summarizes input text.",
    function=text_summarizer
)

registry.register(
    name="word_counter",
    description="Counts words and characters.",
    function=word_counter
)

registry.register(
    name="document_search",
    description="Searches uploaded documents (placeholder).",
    function=document_search_placeholder
)


try:

    print("\nREGISTERED TOOLS")
    print("=" * 40)

    for tool in registry.list_tools():
        print(tool)

    print("\nTESTING TOOL EXECUTION")
    print("=" * 40)

    text = """
    Artificial intelligence is transforming healthcare.
    Machine learning models help doctors detect diseases.
    Natural language processing extracts information from
    clinical records and supports research.
    """

    summary = registry.execute(
        "text_summarizer",
        text=text
    )

    print("\nSummary:")
    print(summary)

    statistics = registry.execute(
        "word_counter",
        text=text
    )

    print("\nText statistics:")
    print(statistics)

    print("\nTOOL REGISTRY WORKING SUCCESSFULLY!")

except Exception as error:
    print("\nTOOL REGISTRY FAILED:")
    print(error)
