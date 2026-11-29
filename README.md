# ForgeAI — The Agent That Builds Agents

## 🎥 Demo Video

Watch Demo Video here → [https://drive.google.com/drive/folders/1MUcR42r7IbJCNvsTsLl1fgT1XCEcH79t?usp=sharing](https://drive.google.com/drive/folders/1MUcR42r7IbJCNvsTsLl1fgT1XCEcH79t?usp=sharing)

> **Note: API Rate Limit**
>
> During the recording, some operations may be interrupted or delayed due to temporary Groq API rate limits on the free tier. These interruptions are related to external API usage restrictions and do not indicate incomplete implementation of the corresponding features. The application requires a valid Groq API key, and successful execution of LLM-dependent operations is subject to the provider's availability and rate limits.

ForgeAI is an AI-powered agent builder that transforms natural-language requirements and uploaded documents into configurable, document-grounded AI agents.

Instead of manually building a separate chatbot for every use case, ForgeAI provides a workflow to define, generate, evaluate, and interact with specialized AI agents.

## ✨ Key Features

- **AI-Powered Intake:** Understands a user's brief and asks clarifying questions to collect structured requirements.
- **Document Grounding:** Uses uploaded documents as the knowledge source for generated agents.
- **Groundability Guard:** Checks whether requested capabilities can be supported by the available documents.
- **Agent Generation:** Generates agent configurations, including system prompts, retrieval settings, tool selection, and output contracts.
- **Evaluation Framework:** Generates test cases and evaluates agent responses for correctness, grounding, and refusal behaviour.
- **Critic-Optimizer:** Analyses evaluation failures and supports targeted improvements through bounded optimization iterations.
- **Generic Chat Runner:** Allows users to interact with generated agents through a common chat interface.
- **Source Attribution:** Displays retrieved document sources alongside agent responses.

## 🛠️ Tech Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, JavaScript |
| Backend | Python, FastAPI |
| LLM Provider | Groq |
| Embeddings | Sentence Transformers |
| Vector Database | ChromaDB |
| Styling | CSS |

## 📁 Project Architecture

```text
ForgeAI/
│
├── backend/
│   └── app/
│       ├── main.py
│       └── ...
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

## 🚀 Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/pragalyajs92/ForgeAI.git
cd ForgeAI
```

### 2. Set Up the Python Environment

```bash
python -m venv venv
```

Activate the environment:

**Windows PowerShell**

```powershell
.\venv\Scripts\Activate.ps1
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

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

**Important:** Never commit your actual API key or `.env` file to GitHub.

### 4. Start the Backend

From the project root, run:

```bash
python -m uvicorn backend.app.main:app --reload --port 8000
```

Backend API:

`http://localhost:8000`

API Documentation:

`http://localhost:8000/docs`

### 5. Start the Frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend:

`http://localhost:5173`

## 💡 Example Use Case

### Procurement Assistant

A user provides a brief describing a procurement assistant and uploads relevant procurement documents.

ForgeAI follows a workflow to:

1. Collect requirements through an AI-powered intake process.
2. Check whether the uploaded documents support the requested capabilities.
3. Generate a specialized procurement agent.
4. Create evaluation cases to test the agent.
5. Evaluate responses and identify failures.
6. Allow users to interact with the generated agent through the chat interface.

## 📊 Evaluation and Reliability

ForgeAI focuses on improving the reliability of generated agents through:

- Document-grounded responses.
- Explicit refusal behaviour for unsupported questions.
- Evaluation using generated test cases.
- Failure classification and targeted optimization.
- Reporting of evaluation results and remaining limitations.

## 📌 Project Status

**Core implementation developed; testing and validation ongoing.**

ForgeAI is an engineering project focused on automated AI agent generation, document-grounded responses, evaluation, and optimization.

## 👩‍💻 Author

**Pragalya J S**

GitHub: [@pragalyajs92](https://github.com/pragalyajs92)
