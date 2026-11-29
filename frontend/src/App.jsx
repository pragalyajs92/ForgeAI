
import { useEffect, useState } from "react";
import {
  Activity, Bot, LayoutDashboard, Plus, MessageSquare,
  FlaskConical, Settings, Bell, ArrowUpRight, FileText,
  CheckCircle2, Menu, X, UploadCloud, Trash2, ArrowLeft,
  LoaderCircle, Sparkles, AlertCircle, Check, ChevronRight
} from "lucide-react";
import "./index.css";
import EvaluationPage from "./EvaluationPage";
import Playground from "./Playground";


const API = "/api";

async function apiRequest(url, options = {}) {
  const response = await fetch(`${API}${url}`, options);
  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const detail = data.detail;
    throw new Error(
      typeof detail === "string" ? detail :
      detail ? JSON.stringify(detail) :
      `Request failed (${response.status})`
    );
  }
  return data;
}

function App() {
  const [page, setPage] = useState("Overview");
  const [apiStatus, setApiStatus] = useState("Checking...");
  const [mobileMenu, setMobileMenu] = useState(false);
  const [createdAgent, setCreatedAgent] = useState(() => {
  try {
    return JSON.parse(localStorage.getItem("forgeai_created_agent")) || null;
  } catch {
    return null;
  }
});

  useEffect(() => {
    apiRequest("/health")
      .then(() => setApiStatus("Connected"))
      .catch(() => setApiStatus("Offline"));
  }, []);

  const navigation = [
    { name: "Overview", icon: LayoutDashboard },
    { name: "My Agents", icon: Bot },
    { name: "Create Agent", icon: Plus },
    { name: "Evaluations", icon: FlaskConical },
    { name: "Playground", icon: MessageSquare },
  ];

  function navigate(nextPage) {
    setPage(nextPage);
    setMobileMenu(false);
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileMenu ? "sidebar-open" : ""}`}>
        <div className="brand">
          <div className="brand-icon"><Bot size={23} /></div>
          <span>Forge<span className="brand-light">AI</span></span>
          <button className="mobile-close" onClick={() => setMobileMenu(false)}>
            <X size={20} />
          </button>
        </div>

        <div className="workspace-label">WORKSPACE</div>
        <div className="workspace-switch">
          <div className="workspace-avatar">F</div>
          <div>
            <strong>My Workspace</strong>
            <small>Personal workspace</small>
          </div>
        </div>

        <div className="nav-label">BUILD</div>
        <nav>
          {navigation.map(({ name, icon: Icon }) => (
            <button
              key={name}
              className={`nav-item ${page === name ? "active" : ""}`}
              onClick={() => navigate(name)}
            >
              <Icon size={18} />
              <span>{name}</span>
              {name === "Create Agent" && <span className="nav-plus">+</span>}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="nav-label">PREFERENCES</div>
          <button className={`nav-item ${page === "Settings" ? "active" : ""}`} onClick={() => navigate("Settings")}>
            <Settings size={18} /><span>Settings</span>
          </button>
          <div className="sidebar-status">
            <span className={`status-dot ${apiStatus === "Connected" ? "online" : ""}`} />
            <div>
              <strong>Backend {apiStatus}</strong>
              <small>FastAPI connection</small>
            </div>
          </div>
          <div className="profile">
            <div className="profile-avatar">P</div>
            <div><strong>My Account</strong><small>Workspace admin</small></div>
          </div>
        </div>
      </aside>

      {mobileMenu && <div className="mobile-overlay" onClick={() => setMobileMenu(false)} />}

      <main className="main-area">
        <header className="topbar">
          <button className="mobile-menu" onClick={() => setMobileMenu(true)}>
            <Menu size={21} />
          </button>
          <div className="breadcrumb">Workspace <span>/</span> {page}</div>
          <div className="topbar-right">
            <div className="connection">
              <span className={`status-dot ${apiStatus === "Connected" ? "online" : ""}`} />
              {apiStatus}
            </div>
            <button className="icon-button"><Bell size={19} /></button>
            <div className="top-avatar">P</div>
          </div>
        </header>

        <div className="page-content">
          {page === "Overview" && <Overview setPage={navigate} apiStatus={apiStatus} />}
          {page === "Create Agent" && (
            <CreateAgent
              onAgentCreated={(agent) => {
  setCreatedAgent(agent);
  localStorage.setItem("forgeai_created_agent", JSON.stringify(agent));
}}
              createdAgent={createdAgent}
            />
          )}
          {page === "My Agents" && (
  <MyAgents
    onOpenAgent={(agent) => {
      setCreatedAgent(agent);
      navigate("Playground");
    }}
  />
)}
          {page === "Evaluations" && <EvaluationPage />}
          {page === "Playground" && <Playground />}
          {page === "Settings" && <Placeholder page={page} />}
        </div>
      </main>
    </div>
  );
}

function Overview({ setPage, apiStatus }) {
  return (
    <>
      <section className="welcome-row">
        <div>
          <div className="eyebrow">YOUR AI WORKSPACE</div>
          <h1>Build intelligent agents.</h1>
          <p className="subtitle">Create, evaluate, and improve AI agents grounded in your own knowledge.</p>
        </div>
        <button className="primary-button" onClick={() => setPage("Create Agent")}>
          <Plus size={18} /> Create an agent
        </button>
      </section>

      <section className="stats-grid">
        <Stat icon={Bot} label="Demo agents" value="2" note="Existing demonstration agents" />
        <Stat icon={FlaskConical} label="Evaluation demos" value="2" note="Reports available" />
        <Stat icon={Activity} label="HR evaluation" value="73.33%" note="15 of 20 cases evaluated" />
        <Stat icon={CheckCircle2} label="Backend status" value={apiStatus} note="FastAPI service" />
      </section>

      <section className="section-block">
        <div className="section-heading">
          <div><h2>Quick actions</h2><p>Pick up where you left off.</p></div>
        </div>
        <div className="quick-grid">
          <QuickAction icon={Plus} title="Create a new agent" description="Describe your agent and upload knowledge." onClick={() => setPage("Create Agent")} />
          <QuickAction icon={FlaskConical} title="Run an evaluation" description="Test your agent's reliability." onClick={() => setPage("Evaluations")} />
          <QuickAction icon={MessageSquare} title="Open playground" description="Chat with your generated agent." onClick={() => setPage("Playground")} />
        </div>
      </section>

      <section className="section-block">
        <div className="section-heading">
          <div><h2>Your demo agents</h2><p>Previously created demonstration agents.</p></div>
          <button className="text-button" onClick={() => setPage("My Agents")}>View all <ArrowUpRight size={15} /></button>
        </div>
        <div className="agent-list">
          <AgentRow initials="HR" color="purple" name="Shore Staff HR Policy Assistant" description="Answers employee questions using HR policy documents." status="Evaluation in progress" score="73.33%" />
          <AgentRow initials="NP" color="orange" name="Northstar Procurement Assistant" description="Answers procurement policy and process questions." status="Evaluated" score="85%" />
        </div>
      </section>

      <section className="info-banner">
        <div className="info-icon"><FileText size={21} /></div>
        <div>
          <strong>Grounded answers. Measurable reliability.</strong>
          <p>ForgeAI generates agents from your documents, tests their responses and reports their quality.</p>
        </div>
      </section>
    </>
  );
}

function Stat({ icon: Icon, label, value, note }) {
  return (
    <div className="stat-card">
      <div className="stat-top"><span>{label}</span><Icon size={19} /></div>
      <div className="stat-value">{value}</div>
      <div className="stat-note">{note}</div>
    </div>
  );
}

function QuickAction({ icon: Icon, title, description, onClick }) {
  return (
    <button className="quick-card" onClick={onClick}>
      <div className="quick-icon"><Icon size={20} /></div>
      <strong>{title}</strong>
      <p>{description}</p>
      <ArrowUpRight className="quick-arrow" size={17} />
    </button>
  );
}

function AgentRow({ initials, color, name, description, status, score }) {
  return (
    <div className="agent-row">
      <div className={`agent-avatar ${color}`}>{initials}</div>
      <div className="agent-details"><strong>{name}</strong><p>{description}</p></div>
      <div className="agent-result">
        <span className="agent-status"><span className="status-dot online" />{status}</span>
        <strong>{score}</strong>
      </div>
      <ArrowUpRight className="row-arrow" size={18} />
    </div>
  );
}

function CreateAgent({ onAgentCreated, createdAgent }) {
  const [brief, setBrief] = useState("");
  const [files, setFiles] = useState([]);
  const [workspaceId, setWorkspaceId] = useState("");
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState([]);
  const [step, setStep] = useState("brief");
  const [result, setResult] = useState(createdAgent);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  function addFiles(selected) {
    const incoming = Array.from(selected || []);
    setFiles((previous) => {
      const merged = [...previous];
      for (const file of incoming) {
        if (!merged.some((item) => item.name === file.name && item.size === file.size)) {
          merged.push(file);
        }
      }
      return merged;
    });
  }

  function removeFile(index) {
    setFiles((previous) => previous.filter((_, i) => i !== index));
  }

  async function startInterview(event) {
    event.preventDefault();
    setError("");

    if (!brief.trim()) {
      setError("Please describe what you want your agent to do.");
      return;
    }
    if (!files.length) {
      setError("Upload at least one knowledge document before starting the interview.");
      return;
    }

    setBusy(true);
    try {
      // 1. Create a workspace.
      const workspace = await apiRequest("/workspaces", { method: "POST" });
      setWorkspaceId(workspace.workspace_id);

      // 2. Upload each selected file. The backend accepts one file per request.
      for (const file of files) {
        const formData = new FormData();
        formData.append("file", file);
        await apiRequest(`/workspaces/${workspace.workspace_id}/upload`, {
          method: "POST",
          body: formData,
        });
      }

      // 3. Ask the backend to inspect documents and generate questions.
      const intake = await apiRequest(
        `/workspaces/${workspace.workspace_id}/intake/questions`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ brief: brief.trim() }),
        }
      );

      const generated = Array.isArray(intake.questions) ? intake.questions : [];
      if (generated.length > 5) {
        throw new Error("The backend returned more than 5 questions. Please check the intake interviewer limit.");
      }

      setQuestions(generated);
      setAnswers(generated.map(() => ""));
      setStep(generated.length ? "interview" : "ready");
    } catch (err) {
      setError(err.message || "Unable to start the interview.");
    } finally {
      setBusy(false);
    }
  }

  async function generateAgent() {
    setError("");

    if (answers.some((answer) => !answer.trim())) {
      setError("Please answer each clarification question before generating your agent.");
      return;
    }

    setBusy(true);
    try {
      const data = await apiRequest(`/workspaces/${workspaceId}/agents`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          brief: brief.trim(),
          answers: answers,
        }),
      });

      setResult(data);
      onAgentCreated({
  ...data,
  workspace_id: workspaceId,
});
      setStep("complete");
    } catch (err) {
      setError(err.message || "Agent generation failed.");
    } finally {
      setBusy(false);
    }
  }

  function reset() {
    setBrief("");
    setFiles([]);
    setWorkspaceId("");
    setQuestions([]);
    setAnswers([]);
    setResult(null);
    setError("");
    setStep("brief");
  }

  const stepNumber = step === "brief" ? 1 : step === "interview" || step === "ready" ? 2 : 3;

  if (step === "complete" && result) {
    return (
      <div className="create-page">
        <div className="success-panel">
          <div className="success-icon"><Check size={28} /></div>
          <div className="eyebrow">AGENT GENERATED</div>
          <h1>{result.agent_name}</h1>
          <p>Your agent has been generated and its uploaded documents have been ingested.</p>
          <div className="result-id"><span>Agent ID</span><code>{result.agent_id}</code></div>
          <div className="result-summary">
            <h3>Generated requirements</h3>
            <pre>{JSON.stringify(result.requirements, null, 2)}</pre>
          </div>
          <div className="result-summary">
            <h3>Agent specification</h3>
            <pre>{JSON.stringify(result.agent_spec, null, 2)}</pre>
          </div>
          <div className="form-actions">
            <button className="secondary-button" onClick={reset}>Create another agent</button>
          </div>
          <p className="small-note">Next: generate the evaluation dataset and test this agent from the Evaluations workflow.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="create-page">
      <div className="create-heading">
        <div>
          <div className="eyebrow">AGENT BUILDER</div>
          <h1>Create your AI agent</h1>
          <p className="subtitle">Describe what you need. ForgeAI will inspect your knowledge documents and interview you before generating an agent.</p>
        </div>
      </div>

      <div className="stepper">
        {["Your brief", "AI interview", "Generate"].map((label, index) => (
          <div className={`stepper-item ${stepNumber >= index + 1 ? "step-active" : ""}`} key={label}>
            <span>{index + 1}</span>{label}
          </div>
        ))}
      </div>

      {step === "brief" && (
        <form className="builder-card" onSubmit={startInterview}>
          <div className="builder-section-title">
            <div className="builder-icon"><Sparkles size={20} /></div>
            <div><h2>What should your agent do?</h2><p>Start with a one-paragraph description in your own words.</p></div>
          </div>

          <label className="field-label" htmlFor="agent-brief">Describe your agent</label>
          <textarea
            id="agent-brief"
            className="brief-input"
            value={brief}
            onChange={(e) => setBrief(e.target.value)}
            placeholder={"Example: I need an HR assistant for shore staff. It should answer questions about leave policies, attendance, holidays and company rules using the HR documents I upload. It should refuse to answer questions that are not supported by those documents."}
            rows={8}
            required
          />
          <div className="field-hint">{brief.length} characters · Include purpose, audience and expected behaviour.</div>

          <div className="upload-heading">
            <div><h2>Knowledge documents</h2><p>Upload the documents your agent should use as its source of truth.</p></div>
          </div>

          <label className="upload-zone">
            <UploadCloud size={29} />
            <strong>Drop your files here or browse</strong>
            <span>Supported formats: PDF, TXT and other backend-supported formats</span>
            <input
              type="file"
              multiple
              onChange={(e) => {
                addFiles(e.target.files);
                e.target.value = "";
              }}
            />
          </label>

          {files.length > 0 && (
            <div className="selected-files">
              <div className="selected-files-heading">{files.length} selected file(s)</div>
              {files.map((file, index) => (
                <div className="selected-file" key={`${file.name}-${file.size}`}>
                  <FileText size={17} />
                  <span>{file.name}</span>
                  <small>{(file.size / 1024).toFixed(1)} KB</small>
                  <button type="button" onClick={() => removeFile(index)} aria-label={`Remove ${file.name}`}><Trash2 size={16} /></button>
                </div>
              ))}
            </div>
          )}

          {error && <ErrorMessage message={error} />}

          <div className="form-actions">
            <button className="primary-button" type="submit" disabled={busy}>
              {busy ? <><LoaderCircle className="spin" size={17} /> Preparing your interview...</> : <>Upload & start AI interview <ChevronRight size={17} /></>}
            </button>
          </div>
        </form>
      )}

      {(step === "interview" || step === "ready") && (
        <div className="builder-card">
          <div className="builder-section-title">
            <div className="builder-icon"><Bot size={20} /></div>
            <div><h2>Let's clarify your requirements</h2><p>ForgeAI inspected your uploaded documents and generated these questions.</p></div>
          </div>

          <div className="document-confirmation">
            <CheckCircle2 size={18} />
            <span>{files.length} document(s) uploaded and inspected successfully.</span>
          </div>

          {questions.map((item, index) => (
            <div className="question-card" key={index}>
              <label className="field-label" htmlFor={`answer-${index}`}>
                Question {index + 1} of {questions.length}
              </label>
              <h3>{typeof item === "string" ? item : item.question || item.text || JSON.stringify(item)}</h3>
              <textarea
                id={`answer-${index}`}
                className="answer-input"
                rows={3}
                placeholder="Type your answer..."
                value={answers[index] || ""}
                onChange={(e) => setAnswers((previous) => previous.map((answer, i) => i === index ? e.target.value : answer))}
              />
            </div>
          ))}

          {questions.length === 0 && (
            <p className="small-note">The interviewer did not return any clarification questions. You can proceed using the brief and documents.</p>
          )}

          {error && <ErrorMessage message={error} />}

          <div className="form-actions">
            <button className="secondary-button" onClick={() => setStep("brief")} disabled={busy}><ArrowLeft size={16} /> Back</button>
            <button className="primary-button" onClick={generateAgent} disabled={busy}>
              {busy ? <><LoaderCircle className="spin" size={17} /> Generating agent...</> : <>Generate my agent <Sparkles size={17} /></>}
            </button>
          </div>
          <p className="small-note">You can ask up to 5 questions. Your answers will be used to build structured requirements and the agent specification.</p>
        </div>
      )}
    </div>
  );
}

function ErrorMessage({ message }) {
  return <div className="error-message"><AlertCircle size={17} /><span>{message}</span></div>;
}


function MyAgents({ onOpenAgent }) {
  const [agents, setAgents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    apiRequest("/agents")
      .then((data) => {
        setAgents(data.agents || []);
      })
      .catch((err) => {
        setError(err.message || "Unable to load agents.");
      })
      .finally(() => {
        setLoading(false);
      });
  }, []);

  return (
    <div className="placeholder-page">
      <div className="eyebrow">FORGEAI WORKSPACE</div>
      <h1>My Agents</h1>
      <p>Your generated AI agents.</p>

      {loading && <p>Loading your agents...</p>}

      {error && <ErrorMessage message={error} />}

      {!loading && !error && agents.length > 0 && (
        <div className="agent-list">
          {agents.map((agent, index) => (
            <button
              className="agent-row agent-row-clickable"
              key={agent.agent_id}
              onClick={() => onOpenAgent(agent)}
            >
              <div className={`agent-avatar ${index % 2 === 0 ? "purple" : "orange"}`}>
                {agent.agent_name
                  .split(" ")
                  .map((word) => word[0])
                  .slice(0, 2)
                  .join("")
                  .toUpperCase()}
              </div>

              <div className="agent-details">
                <strong>{agent.agent_name}</strong>
                <p>Agent ID: {agent.agent_id}</p>
              </div>

              <div className="agent-result">
                <span className="agent-status">
                  <span className="status-dot online" />
                  Available
                </span>
              </div>

              <ArrowUpRight className="row-arrow" size={18} />
            </button>
          ))}
        </div>
      )}

      {!loading && !error && agents.length === 0 && (
        <div className="coming-card">
          <Bot size={28} />
          <h2>No agents found</h2>
          <p>Generate an agent to see it here.</p>
        </div>
      )}
    </div>
  );
}


function Placeholder({ page }) {
  const descriptions = {
    Evaluations: "Generate and run the mandatory 20-case evaluation set for your agents.",
    Playground: "Chat with your generated agent using the generic agent runner.",
    Settings: "Manage your workspace preferences.",
  };

  return (
    <div className="placeholder-page">
      <div className="eyebrow">FORGEAI WORKSPACE</div>
      <h1>{page}</h1>
      <p>{descriptions[page]}</p>
      <div className="coming-card">
        <div className="coming-icon"><Bot size={26} /></div>
        <h2>{page} workflow</h2>
        <p>This section is the next part we'll connect to your existing backend.</p>
      </div>
    </div>
  );
}

export default App;
