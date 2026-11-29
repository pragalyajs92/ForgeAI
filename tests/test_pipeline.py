
import json

from backend.app.runner.pipeline import ForgeAIPipeline

pipeline = ForgeAIPipeline()

question = "How does machine learning help doctors?"

try:
    print("RUNNING COMPLETE FORGEAI PIPELINE...\n")

    result = pipeline.run(question)

    print("=" * 50)
    print("FINAL ANSWER")
    print("=" * 50)

    print(result["answer"])

    print("\nSOURCES:")
    for source in result["sources"]:
        print("-", source)

    print("\nGROUNDABILITY:")
    print(json.dumps(result["evaluation"], indent=4))

    print("\nFINAL GROUNDED STATUS:", result["grounded"])

except Exception as error:
    print("\nPIPELINE FAILED:")
    print(error)
