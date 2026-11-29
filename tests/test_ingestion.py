
from backend.app.ingestion.ingestion_pipeline import IngestionPipeline

try:
    print("STARTING DOCUMENT INGESTION...\n")

    pipeline = IngestionPipeline()

    results = pipeline.ingest_directory(
        directory_path="data/test_hr_docs"
    )

    for result in results:
        print("\nDocument:", result["filename"])
        print("Chunks created:", result["chunks_created"])
        print("Chunks stored:", result["chunks_stored"])
        print("Status:", result["status"])

    print("\nDOCUMENT INGESTION COMPLETED!")

except Exception as error:
    print("\nDOCUMENT INGESTION FAILED:")
    print(error)
