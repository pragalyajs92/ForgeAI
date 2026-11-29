
from backend.app.tools.basic_tools import text_summarizer

sample_text = """
Machine learning models can assist doctors in detecting
diseases from medical images. Natural language processing
helps extract useful information from clinical records.
Artificial intelligence is transforming healthcare by
supporting medical professionals in analysing information.
"""

try:
    print("FORGEAI SUMMARIZER TEST\n")

    summary = text_summarizer(sample_text)

    print("ORIGINAL TEXT:")
    print(sample_text)

    print("\nGENERATED SUMMARY:")
    print(summary)

except Exception as error:
    print("SUMMARIZATION FAILED:")
    print(error)
