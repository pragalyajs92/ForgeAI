# ForgeAI — The Agent That Builds Agents

ForgeAI is an AI-powered agent builder that transforms natural-language requirements and uploaded documents into configurable, document-grounded AI agents.

Instead of manually building a separate chatbot for every use case, ForgeAI provides a workflow to define, generate, evaluate, and interact with specialized AI agents.

## Key Features

- **AI-Powered Intake:** Understands a user's brief and asks clarifying questions to collect structured requirements.
- **Document Grounding:** Uses uploaded documents as the knowledge source for generated agents.
- **Groundability Guard:** Checks whether requested capabilities can be supported by the available documents.
- **Agent Generation:** Generates agent configurations, including system prompts, retrieval settings, tool selection, and output contracts.
- **Evaluation Framework:** Generates test cases and evaluates agent responses for correctness, grounding, and refusal behaviour.
- **Critic-Optimizer:** Analyses evaluation failures and supports targeted improvements through bounded optimization iterations.
- **Generic Chat Runner:** Allows users to interact with generated agents through a common chat interface.
- **Source Attribution:** Displays retrieved document sources alongside agent responses.

## Tech Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, JavaScript |
| Backend | Python, FastAPI |
| LLM Provider | Groq |
| Embeddings | Sentence Transformers |
| Vector Database | ChromaDB |
| Styling | CSS |

## Project Architecture

```text
ForgeAI/
│
├── backend/
│   └── app/
│       ├── main.py
│       ├── ...
│
├── frontend/
│   ├── src/
│   ├── package.json
│   └── ...
│
├── artifacts/
│   └── demo_procurement/
│
├── docs/
│   └── demo_procurement_brief.md
│
├── tests/
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/pragalyajs92/ForgeAI.git
cd ForgeAI
```

### 2. Set up the Python environment

```bash
python -m venv venv
```

Activate the environment:

**Windows PowerShell**
```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file in the project root using `.env.example` as a reference.

Add your Groq API key:

```env
APP_NAME=ForgeAI
APP_ENV=development
DEBUG=True

LLM_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key

EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
VECTOR_DB_PATH=./chroma_db
```

Never commit your actual API key or `.env` file.

### 4. Start the backend

```bash
python -m uvicorn backend.app.main:app --reload --port 8000
```

Backend API:
`http://localhost:8000`

API documentation:
`http://localhost:8000/docs`

### 5. Start the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend:
`http://localhost:5173`

## Example Use Case

**Procurement Assistant**

A user provides a brief describing a procurement assistant and uploads relevant procurement documents.

ForgeAI can then:

1. Collect requirements through an AI-powered intake process.
2. Check whether the uploaded documents support the requested capabilities.
3. Generate a specialized procurement agent.
4. Create evaluation cases to test its behaviour.
5. Evaluate responses and identify failures.
6. Allow users to interact with the generated agent.

## Evaluation and Reliability

ForgeAI focuses on making generated agents more reliable through:

- Document-grounded responses.
- Explicit refusal behaviour for unsupported questions.
- Evaluation using generated test cases.
- Failure classification and targeted optimization.
- Reporting of evaluation results and remaining limitations.

## Project Status

**Development in progress.**

ForgeAI is being developed as part of an engineering project focused on automated AI agent generation, evaluation, and optimization.

## Author

**Pragalya J S**

GitHub: [@pragalyajs92](https://github.com/pragalyajs92)