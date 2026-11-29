
from backend.app.tools.tool_registry import ToolRegistry
from backend.app.tools.tool_executor import ToolExecutor

from backend.app.tools.basic_tools import (
    text_summarizer,
    word_counter,
    document_search_placeholder
)


registry = ToolRegistry()

registry.register(
    "text_summarizer",
    "Summarizes input text.",
    text_summarizer
)

registry.register(
    "word_counter",
    "Counts words and characters.",
    word_counter
)

registry.register(
    "document_search",
    "Searches uploaded documents.",
    document_search_placeholder
)


executor = ToolExecutor(registry)


text = """
Artificial intelligence is transforming healthcare.
Machine learning models help doctors detect diseases
from medical images. Natural language processing
extracts useful information from clinical records.
These technologies support medical research.
"""


try:
    print("EXECUTING REGISTERED TOOL...\n")

    result = executor.execute_tool(
        tool_name="text_summarizer",
        arguments={"text": text}
    )

    print("TOOL EXECUTION RESULT")
    print("=" * 40)
    print(result)

except Exception as error:
    print("EXECUTION FAILED:", error)
