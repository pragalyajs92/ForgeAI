
import json
import shutil
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.app.core.config import (
    APP_NAME,
    DATA_DIR,
    ARTIFACTS_DIR,
)
from backend.app.ingestion.document_loader import SUPPORTED_FORMATS
from backend.app.ingestion.ingestion_pipeline import IngestionPipeline
from backend.app.intake.intake_interviewer import IntakeInterviewer
from backend.app.generator.spec_generator import generate_agent_spec
from backend.app.runner.agent_executor import AgentExecutor
from backend.app.evaluation.eval_generator import EvalGenerator
from backend.app.evaluation.evaluation_judge import EvaluationJudge


# --------------------------------------------------
# APPLICATION
# --------------------------------------------------

app = FastAPI(
    title=APP_NAME,
    description="ForgeAI - The Agent That Builds Agents",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# DIRECTORIES AND SERVICES
# --------------------------------------------------

WORKSPACES_DIR = DATA_DIR / "workspaces"
AGENTS_DIR = ARTIFACTS_DIR / "agents"

WORKSPACES_DIR.mkdir(parents=True, exist_ok=True)
AGENTS_DIR.mkdir(parents=True, exist_ok=True)

intake_interviewer = IntakeInterviewer()

ingestion_pipeline = None
agent_executor = None


def get_ingestion_pipeline():
    global ingestion_pipeline

    if ingestion_pipeline is None:
        ingestion_pipeline = IngestionPipeline()

    return ingestion_pipeline


def get_agent_executor():
    global agent_executor

    if agent_executor is None:
        agent_executor = AgentExecutor()

    return agent_executor


def validate_id(value: str) -> str:
    try:
        return str(uuid.UUID(value))
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(
            status_code=400,
            detail="Invalid workspace or agent ID.",
        )


def get_workspace_path(workspace_id: str) -> Path:
    workspace_id = validate_id(workspace_id)
    path = WORKSPACES_DIR / workspace_id

    if not path.exists() or not path.is_dir():
        raise HTTPException(
            status_code=404,
            detail="Workspace not found.",
        )

    return path


def get_agent_spec_path(agent_id: str) -> Path:
    agent_id = validate_id(agent_id)
    path = AGENTS_DIR / agent_id / "agent_spec.json"

    if not path.exists():
        raise HTTPException(
            status_code=404,
            detail="Agent not found.",
        )

    return path


# --------------------------------------------------
# REQUEST MODELS
# --------------------------------------------------

class IntakeRequest(BaseModel):
    brief: str = Field(min_length=1)


class AgentCreationRequest(BaseModel):
    brief: str = Field(min_length=1)
    answers: list[str] = Field(default_factory=list)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    evaluate_grounding: bool = False


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/")
def root():
    return {
        "application": APP_NAME,
        "message": "ForgeAI API is running.",
        "status": "healthy",
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "application": APP_NAME,
    }


@app.get("/api/agents")
def list_agents():
    agents = []

    for agent_folder in AGENTS_DIR.iterdir():
        spec_path = agent_folder / "agent_spec.json"

        if not agent_folder.is_dir() or not spec_path.exists():
            continue

        try:
            with spec_path.open("r", encoding="utf-8") as file:
                agent_spec = json.load(file)

            agents.append({
                "agent_id": agent_folder.name,
                "agent_name": agent_spec.get(
                    "agent_name", "Unnamed Agent"
                ),
            })

        except (OSError, json.JSONDecodeError):
            continue

    return {
        "agents": sorted(
            agents,
            key=lambda agent: agent["agent_name"].lower()
        )
    }

# --------------------------------------------------
# DOCUMENT UPLOAD
# --------------------------------------------------

@app.post("/api/workspaces")
def create_workspace():
    workspace_id = str(uuid.uuid4())

    workspace_path = WORKSPACES_DIR / workspace_id
    workspace_path.mkdir(parents=True, exist_ok=True)

    return {
        "workspace_id": workspace_id,
        "status": "created",
    }


@app.post("/api/workspaces/{workspace_id}/upload")
def upload_documents(
    workspace_id: str,
    file: UploadFile = File(...),
):
    workspace_path = get_workspace_path(workspace_id)

    filename = Path(file.filename or "").name

    if not filename:
        raise HTTPException(
            status_code=400,
            detail="Invalid filename.",
        )

    extension = Path(filename).suffix.lower()

    if extension not in SUPPORTED_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format: {extension}",
        )

    destination = workspace_path / filename

    if destination.exists():
        raise HTTPException(
            status_code=409,
            detail=f"File already exists: {filename}",
        )

    try:
        with destination.open("wb") as output:
            shutil.copyfileobj(file.file, output)

        return {
            "workspace_id": workspace_id,
            "uploaded_files": [filename],
            "count": 1,
            "status": "success",
        }

    finally:
        file.file.close()




# --------------------------------------------------
# INTAKE INTERVIEW
# --------------------------------------------------

@app.post("/api/workspaces/{workspace_id}/intake/questions")
def generate_intake_questions(
    workspace_id: str,
    request: IntakeRequest,
):
    workspace_path = get_workspace_path(workspace_id)

    try:
        documents = intake_interviewer.inspect_documents(
            str(workspace_path)
        )

        if not documents:
            raise HTTPException(
                status_code=400,
                detail="No supported documents found in this workspace.",
            )

        questions = intake_interviewer.generate_questions(
            brief=request.brief,
            documents=documents,
        )

        return {
            "workspace_id": workspace_id,
            "questions": questions,
            "question_count": len(questions),
            "documents": [
                {
                    "filename": doc["filename"],
                    "file_type": doc["file_type"],
                    "character_count": doc["character_count"],
                }
                for doc in documents
            ],
            "status": "success",
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )


# --------------------------------------------------
# AGENT GENERATION
# --------------------------------------------------

@app.post("/api/workspaces/{workspace_id}/agents")
def create_agent(
    workspace_id: str,
    request: AgentCreationRequest,
):
    workspace_path = get_workspace_path(workspace_id)

    try:
        # 1. Inspect uploaded documents.
        documents = intake_interviewer.inspect_documents(
            str(workspace_path)
        )

        if not documents:
            raise HTTPException(
                status_code=400,
                detail="No supported documents found.",
            )

        # 2. Generate structured requirements.
        requirements = intake_interviewer.build_requirements(
            brief=request.brief,
            documents=documents,
            answers=request.answers,
        )

        # 3. Generate the agent specification.
        # GroundabilityGuard runs inside this function.
        specification = generate_agent_spec(
            requirements=requirements,
            documents=documents,
        )

        # 4. Create a unique agent ID.
        agent_id = str(uuid.uuid4())
        # Preserve the original document workspace for evaluation.
        specification["workspace_id"] = workspace_id

        agent_directory = AGENTS_DIR / agent_id
        agent_directory.mkdir(parents=True, exist_ok=True)

        # 5. Save requirements and specification.
        with (
            (agent_directory / "intake_requirements.json").open(
                "w", encoding="utf-8"
            ) as file
        ):
            json.dump(requirements, file, indent=4)

        with (
            (agent_directory / "agent_spec.json").open(
                "w", encoding="utf-8"
            ) as file
        ):
            json.dump(specification, file, indent=4)

        # 6. Ingest documents into ChromaDB.
        ingestion_results = []

        pipeline = get_ingestion_pipeline()

        for file_path in sorted(workspace_path.iterdir()):
            if (
                file_path.is_file()
                and file_path.suffix.lower() in SUPPORTED_FORMATS
            ):
                result = pipeline.ingest_file(
                    file_path=str(file_path),
                    chunk_size=specification.get(
                        "retrieval_config", {}
                    ).get("chunk_size", 500),
                    overlap=specification.get(
                        "retrieval_config", {}
                    ).get("chunk_overlap", 100),
                )

                ingestion_results.append(result)

        return {
            "agent_id": agent_id,
            "agent_name": specification["agent_name"],
            "requirements": requirements,
            "agent_spec": specification,
            "ingestion": ingestion_results,
            "status": "created",
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )


# --------------------------------------------------
# LIST SAVED AGENTS
# --------------------------------------------------

@app.get("/api/agents")
def list_agents():
    agents = []

    for agent_directory in AGENTS_DIR.iterdir():
        if not agent_directory.is_dir():
            continue

        spec_path = agent_directory / "agent_spec.json"

        if not spec_path.exists():
            continue

        try:
            with spec_path.open("r", encoding="utf-8") as file:
                specification = json.load(file)

            agent_id = agent_directory.name
            required_documents = set(
                specification.get("source_documents", [])
            )

            # Find the original workspace containing these documents.
            workspace_id = None

            for workspace_directory in WORKSPACES_DIR.iterdir():
                if not workspace_directory.is_dir():
                    continue

                available_documents = {
                    path.name
                    for path in workspace_directory.iterdir()
                    if path.is_file()
                }

                if required_documents.issubset(available_documents):
                    workspace_id = workspace_directory.name
                    break

            if not workspace_id:
                continue

            report_path = (
                agent_directory / "evaluation_report.json"
            )
            evaluation_path = (
                agent_directory / "evaluation_set.json"
            )

            evaluation_report = None

            if report_path.exists():
                with report_path.open("r", encoding="utf-8") as file:
                    evaluation_report = json.load(file)

            agents.append({
                "agent_id": agent_id,
                "agent_name": specification.get(
                    "agent_name", "Generated Agent"
                ),
                "workspace_id": workspace_id,
                "description": specification.get(
                    "description", ""
                ),
                "evaluation_generated": evaluation_path.exists(),
                "evaluation_report": evaluation_report,
            })

        except (OSError, json.JSONDecodeError):
            continue

    return {
        "agents": agents,
        "count": len(agents),
    }

# --------------------------------------------------
# GENERATED AGENT CHAT
# --------------------------------------------------

@app.post("/api/agents/{agent_id}/chat")
def chat_with_agent(
    agent_id: str,
    request: ChatRequest,
):
    spec_path = get_agent_spec_path(agent_id)

    try:
        with spec_path.open("r", encoding="utf-8") as file:
            agent_spec = json.load(file)

        result = get_agent_executor().execute(
            agent_spec=agent_spec,
            task=request.message,
            evaluate_grounding=request.evaluate_grounding,
        )

        return {
            "agent_id": agent_id,
            "agent_name": result["agent_name"],
            "question": request.message,
            "answer": result["output"],
            "sources": result["sources"],
            "tool_executions": result["tool_executions"],
            "grounded": result["grounded"],
            "grounding_status": result["grounding_status"],
            "retrieval_empty": result["retrieval_empty"],
            "status": result["status"],
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )

# --------------------------------------------------
# AUTOMATIC EVALUATION
# --------------------------------------------------

@app.post("/api/agents/{agent_id}/evaluation/generate")
def generate_agent_evaluation(
    agent_id: str,
    workspace_id: str,
):
    """
    Generate and save the mandatory 20-case evaluation dataset.
    """

    spec_path = get_agent_spec_path(agent_id)
    workspace_path = get_workspace_path(workspace_id)

    try:
        with spec_path.open("r", encoding="utf-8") as file:
            agent_spec = json.load(file)

        requirements_path = (
            spec_path.parent / "intake_requirements.json"
        )

        if not requirements_path.exists():
            raise HTTPException(
                status_code=404,
                detail="Agent requirements file not found.",
            )

        with requirements_path.open("r", encoding="utf-8") as file:
            requirements = json.load(file)

        # Inspect the original documents.
        documents = intake_interviewer.inspect_documents(
            str(workspace_path)
        )

        if not documents:
            raise HTTPException(
                status_code=400,
                detail="No documents found in the workspace.",
            )

        # Verify that this workspace contains the agent's source docs.
        available_filenames = {
            document["filename"] for document in documents
        }

        required_filenames = set(
            agent_spec.get("source_documents", [])
        )

        missing_documents = required_filenames - available_filenames

        if missing_documents:
            raise HTTPException(
                status_code=400,
                detail={
                    "message": "Workspace does not contain all agent source documents.",
                    "missing_documents": sorted(missing_documents),
                },
            )

        # Generate the 20 evaluation cases.
        generator = EvalGenerator()

        evaluation_set = generator.generate_eval_set(
            requirements=requirements,
            documents=documents,
            agent_spec=agent_spec,
        )

        # Save the evaluation dataset.
        evaluation_path = (
            spec_path.parent / "evaluation_set.json"
        )

        with evaluation_path.open("w", encoding="utf-8") as file:
            json.dump(evaluation_set, file, indent=4, ensure_ascii=False)

        return {
            "agent_id": agent_id,
            "agent_name": agent_spec["agent_name"],
            "workspace_id": workspace_id,
            "evaluation_set_path": str(evaluation_path),
            "total_cases": evaluation_set["total_cases"],
            "category_counts": evaluation_set["category_counts"],
            "status": "generated",
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )


@app.post("/api/agents/{agent_id}/evaluation/run")
def run_agent_evaluation(agent_id: str):
    """
    Run or resume the saved evaluation dataset.

    Evaluates two cases per API request and saves progress
    after every successfully completed case.
    """

    spec_path = get_agent_spec_path(agent_id)
    agent_directory = spec_path.parent

    evaluation_path = agent_directory / "evaluation_set.json"

    checkpoint_path = (
        agent_directory / "evaluation_checkpoint.json"
    )

    report_path = (
        agent_directory / "evaluation_report.json"
    )

    if not evaluation_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Evaluation dataset not found. Generate it first.",
        )

    try:
        with spec_path.open("r", encoding="utf-8") as file:
            agent_spec = json.load(file)

        with evaluation_path.open("r", encoding="utf-8") as file:
            evaluation_set = json.load(file)

        # Initialize the independent evaluation judge.
        judge = EvaluationJudge()

        # Evaluate two cases per execution and resume
        # automatically from the previous checkpoint.
        evaluation_report = judge.evaluate_dataset(
            evaluation_set=evaluation_set,
            agent_spec=agent_spec,
            checkpoint_path=str(checkpoint_path),
            max_cases_per_run=1,
            resume=True,
        )

        # Save the cumulative report after every batch.
        with report_path.open("w", encoding="utf-8") as file:
            json.dump(
                evaluation_report,
                file,
                indent=4,
                ensure_ascii=False,
            )

        return {
            "agent_id": agent_id,
            "agent_name": evaluation_report["agent_name"],

            "total_cases": evaluation_report["total_cases"],
            "evaluated_cases": evaluation_report["evaluated_cases"],
            "remaining_cases": evaluation_report["remaining_cases"],

            "passed": evaluation_report["passed"],
            "failed": evaluation_report["failed"],

            "score_percentage": evaluation_report["score_percentage"],

            "category_scores": evaluation_report["category_scores"],
            "failure_summary": evaluation_report["failure_summary"],

            "report_path": str(report_path),
            "checkpoint_path": str(checkpoint_path),

            "status": evaluation_report["status"],
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )

# --------------------------------------------------
# RUN
# --------------------------------------------------

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "backend.app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
    )
