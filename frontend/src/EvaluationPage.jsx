
import { useEffect, useRef, useState } from "react";
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  ChevronDown,
  FileCheck2,
  FlaskConical,
  LoaderCircle,
  Play,
  RefreshCw,
  RotateCcw,
  ShieldCheck,
  Square,
  Target,
  XCircle,
} from "lucide-react";
import "./index.css";

const API = "/api";

async function apiRequest(url, options = {}) {
  const response = await fetch(`${API}${url}`, options);
  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : data.detail
          ? JSON.stringify(data.detail)
          : `Request failed (${response.status})`
    );
  }

  return data;
}

function formatCategory(value = "") {
  return value
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function MetricCard({ icon: Icon, label, value, note }) {
  return (
    <div className="eval-metric-card">
      <div className="eval-metric-top">
        <span>{label}</span>
        <Icon size={19} />
      </div>
      <strong>{value}</strong>
      <small>{note}</small>
    </div>
  );
}

export default function EvaluationPage() {
  const [agents, setAgents] = useState([]);
  const [selectedId, setSelectedId] = useState("");
  const [loadingAgents, setLoadingAgents] = useState(true);
  const [generation, setGeneration] = useState(null);
  const [report, setReport] = useState(null);
  const [generating, setGenerating] = useState(false);
  const [running, setRunning] = useState(false);
  const [stopping, setStopping] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const stopRef = useRef(false);

  const agent = agents.find((item) => item.agent_id === selectedId);

  async function loadAgents() {
    setLoadingAgents(true);
    setError("");

    try {
      const data = await apiRequest("/agents");
      const list = Array.isArray(data.agents) ? data.agents : [];

      setAgents(list);

      setSelectedId((current) => {
        if (current && list.some((item) => item.agent_id === current)) {
          return current;
        }
        return list[0]?.agent_id || "";
      });
    } catch (err) {
      setError(err.message || "Unable to load saved agents.");
    } finally {
      setLoadingAgents(false);
    }
  }

  useEffect(() => {
    loadAgents();
  }, []);

  useEffect(() => {
    setError("");
    setNotice("");

    if (!agent) {
      setGeneration(null);
      setReport(null);
      return;
    }

    const existingReport = agent.evaluation_report || null;

    setReport(existingReport);

    if (agent.evaluation_generated) {
      const categoryCounts = {};

      Object.entries(existingReport?.category_scores || {}).forEach(
        ([category, values]) => {
          categoryCounts[category] = values.total;
        }
      );

      setGeneration({
        total_cases: existingReport?.total_cases || 0,
        category_counts: categoryCounts,
      });
    } else {
      setGeneration(null);
    }
  }, [selectedId, agents]);

  const evaluated = report?.evaluated_cases ?? 0;
  const total =
    report?.total_cases ??
    generation?.total_cases ??
    0;
  const remaining =
    report?.remaining_cases ??
    Math.max(total - evaluated, 0);
  const passed = report?.passed ?? 0;
  const failed = report?.failed ?? 0;
  const score = report?.score_percentage;

  const progress = total > 0
    ? Math.round((evaluated / total) * 100)
    : 0;

  const categories = generation?.category_counts || {};
  const categoryScores = report?.category_scores || {};
  const failureSummary = report?.failure_summary || {};

  async function generateDataset() {
    if (!agent?.agent_id || !agent?.workspace_id) return;

    setGenerating(true);
    setError("");
    setNotice("");

    try {
      const data = await apiRequest(
        `/agents/${agent.agent_id}/evaluation/generate?workspace_id=${encodeURIComponent(agent.workspace_id)}`,
        { method: "POST" }
      );

      setGeneration(data);
      setReport(null);
      setNotice("Evaluation dataset generated successfully.");

      await loadAgents();
    } catch (err) {
      setError(err.message || "Could not generate evaluation dataset.");
    } finally {
      setGenerating(false);
    }
  }

  async function runEvaluation() {
    if (!agent || running) return;

    stopRef.current = false;
    setRunning(true);
    setStopping(false);
    setError("");
    setNotice("");

    try {
      let latest = report;

      while (!stopRef.current) {
        const data = await apiRequest(
          `/agents/${agent.agent_id}/evaluation/run`,
          { method: "POST" }
        );

        latest = data;
        setReport(data);

        if (
          data.status === "completed" ||
          data.remaining_cases <= 0
        ) {
          setNotice("All evaluation cases have been completed.");
          break;
        }
      }

      if (stopRef.current && latest) {
        setNotice(
          "Evaluation paused. Completed cases have been saved."
        );
      }
    } catch (err) {
      setError(err.message || "Evaluation could not continue.");
    } finally {
      setRunning(false);
      setStopping(false);
      stopRef.current = false;
      await loadAgents();
    }
  }

  function stopEvaluation() {
    stopRef.current = true;
    setStopping(true);
  }

  return (
    <div className="evaluation-page">
      <div className="eval-page-heading">
        <div>
          <div className="eyebrow">QUALITY & RELIABILITY</div>
          <h1>Agent evaluations</h1>
          <p className="eval-subtitle">
            Measure how reliably your agents answer, refuse and handle edge cases.
          </p>
        </div>

        <button
          className="secondary-button"
          onClick={loadAgents}
          disabled={loadingAgents || running}
        >
          <RefreshCw size={15} />
          Refresh agents
        </button>
      </div>

      <section className="eval-agent-selector-card">
        <div>
          <label htmlFor="eval-agent-select">Select an agent</label>
          <p>Choose a saved agent to inspect or run its evaluation.</p>
        </div>

        <div className="eval-select-wrap">
          <select
            id="eval-agent-select"
            value={selectedId}
            onChange={(event) => setSelectedId(event.target.value)}
            disabled={loadingAgents || agents.length === 0 || running}
          >
            {agents.length === 0 && (
              <option value="">No saved agents found</option>
            )}

            {agents.map((item) => (
              <option key={item.agent_id} value={item.agent_id}>
                {item.agent_name}
              </option>
            ))}
          </select>
          <ChevronDown size={17} />
        </div>
      </section>

      {loadingAgents ? (
        <div className="eval-empty-state">
          <LoaderCircle className="spin" size={28} />
          <h2>Loading saved agents</h2>
          <p>Fetching agent information from your ForgeAI backend.</p>
        </div>
      ) : !agent ? (
        <div className="eval-empty-state">
          <div className="eval-empty-icon">
            <FlaskConical size={28} />
          </div>
          <h2>No saved agents found</h2>
          <p>
            Generate an agent first. It will appear here when the backend
            has saved its specification.
          </p>
        </div>
      ) : (
        <>
          <section className="eval-intro-card">
            <div className="eval-intro-icon">
              <Target size={23} />
            </div>
            <div className="eval-intro-copy">
              <h2>{agent.agent_name}</h2>
              <p>{agent.description || "Generated AI agent"}</p>
              <div className="eval-agent-id">
                Agent ID: <code>{agent.agent_id}</code>
              </div>
            </div>
          </section>

          {!generation ? (
            <section className="eval-setup-card">
              <div className="eval-card-heading">
                <div>
                  <h2>Prepare your evaluation</h2>
                  <p>
                    Generate document-grounded test cases for this agent.
                  </p>
                </div>
                <div className="eval-heading-icon">
                  <FileCheck2 size={21} />
                </div>
              </div>

              <div className="eval-check-list">
                <div><CheckCircle2 size={17} /> Saved agent specification</div>
                <div><CheckCircle2 size={17} /> Original knowledge documents</div>
                <div><CheckCircle2 size={17} /> Structured requirements</div>
                <div><FlaskConical size={17} /> Evaluation dataset not generated</div>
              </div>

              <button
                className="primary-button"
                onClick={generateDataset}
                disabled={generating || !agent.workspace_id}
              >
                {generating
                  ? <><LoaderCircle className="spin" size={17} /> Generating...</>
                  : <><FlaskConical size={17} /> Generate evaluation dataset</>}
              </button>

              {!agent.workspace_id && (
                <p className="eval-footnote">
                  This agent has no workspace ID. Its original document
                  workspace must be linked before generating evaluations.
                </p>
              )}
            </section>
          ) : (
            <>
              <section className="eval-dataset-banner">
                <div className="eval-dataset-icon">
                  <CheckCircle2 size={22} />
                </div>
                <div>
                  <strong>Evaluation dataset available</strong>
                  <p>
                    {total} test cases are associated with this agent.
                  </p>
                </div>
                <span className="eval-generated-tag">Ready</span>
              </section>

              {Object.keys(categories).length > 0 && (
                <section className="eval-category-grid">
                  {Object.entries(categories).map(([category, count]) => (
                    <div className="eval-category-card" key={category}>
                      <span>{formatCategory(category)}</span>
                      <strong>{count}</strong>
                      <small>Test cases</small>
                    </div>
                  ))}
                </section>
              )}

              <section className="eval-results-section">
                <div className="eval-section-heading">
                  <div>
                    <h2>Evaluation results</h2>
                    <p>Results returned by your evaluation judge.</p>
                  </div>

                  {report && (
                    <span className={`eval-status-tag ${
                      report.status === "completed" ? "complete" : "progress"
                    }`}>
                      {formatCategory(report.status)}
                    </span>
                  )}
                </div>

                <div className="eval-metrics-grid">
                  <MetricCard
                    icon={FileCheck2}
                    label="Evaluated"
                    value={`${evaluated}/${total}`}
                    note={`${remaining} remaining`}
                  />
                  <MetricCard
                    icon={CheckCircle2}
                    label="Passed"
                    value={passed}
                    note="Cases passed"
                  />
                  <MetricCard
                    icon={XCircle}
                    label="Failed"
                    value={failed}
                    note="Cases failed"
                  />
                  <MetricCard
                    icon={Target}
                    label="Current score"
                    value={score == null ? "—" : `${score}%`}
                    note="Actual evaluation score"
                  />
                </div>

                <div className="eval-progress-card">
                  <div className="eval-progress-heading">
                    <strong>Evaluation progress</strong>
                    <span>{progress}%</span>
                  </div>

                  <div className="eval-progress-track">
                    <div
                      className="eval-progress-fill"
                      style={{ width: `${progress}%` }}
                    />
                  </div>

                  <div className="eval-progress-caption">
                    {evaluated} completed · {remaining} remaining · {total} total
                  </div>
                </div>

                <div className="eval-action-row">
                  <div>
                    <strong>
                      {running ? "Evaluation is running" : "Evaluation controls"}
                    </strong>
                    <p>
                      The backend evaluates one case per request and saves
                      progress between requests.
                    </p>
                  </div>

                  {running ? (
                    <button
                      className="secondary-button"
                      onClick={stopEvaluation}
                    >
                      <Square size={15} />
                      {stopping ? "Stopping..." : "Pause evaluation"}
                    </button>
                  ) : (
                    <button
                      className="primary-button"
                      onClick={runEvaluation}
                      disabled={remaining === 0}
                    >
                      {remaining === 0
                        ? <><CheckCircle2 size={17} /> Evaluation complete</>
                        : report
                          ? <><RotateCcw size={17} /> Resume evaluation</>
                          : <><Play size={17} /> Run evaluation</>}
                    </button>
                  )}
                </div>
              </section>

              {Object.keys(categoryScores).length > 0 && (
                <section className="eval-results-section">
                  <div className="eval-section-heading">
                    <div>
                      <h2>Performance by category</h2>
                      <p>Actual category-level evaluation results.</p>
                    </div>
                    <ShieldCheck size={21} color="#7166df" />
                  </div>

                  <div className="eval-score-list">
                    {Object.entries(categoryScores).map(([category, data]) => (
                      <div className="eval-score-row" key={category}>
                        <div className="eval-score-name">
                          <strong>{formatCategory(category)}</strong>
                          <span>{data.evaluated} of {data.total} evaluated</span>
                        </div>

                        <div className="eval-score-counts">
                          <span className="eval-pass-count">
                            {data.passed} passed
                          </span>
                          <span className="eval-fail-count">
                            {data.failed} failed
                          </span>
                        </div>

                        <div className="eval-mini-track">
                          <div
                            className="eval-mini-fill"
                            style={{
                              width: `${
                                data.evaluated
                                  ? (data.passed / data.evaluated) * 100
                                  : 0
                              }%`,
                            }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </section>
              )}

              {Object.keys(failureSummary).length > 0 && (
                <section className="eval-results-section">
                  <div className="eval-section-heading">
                    <div>
                      <h2>Failure analysis</h2>
                      <p>Failure classifications from the evaluation report.</p>
                    </div>
                    <Activity size={21} color="#7166df" />
                  </div>

                  <div className="eval-failure-grid">
                    {Object.entries(failureSummary).map(([failure, count]) => (
                      <div className="eval-failure-card" key={failure}>
                        <span>{formatCategory(failure)}</span>
                        <strong>{count}</strong>
                      </div>
                    ))}
                  </div>
                </section>
              )}
            </>
          )}
        </>
      )}

      {notice && (
        <div className="eval-notice">
          <CheckCircle2 size={17} /> {notice}
        </div>
      )}

      {error && (
        <div className="eval-error-message">
          <AlertCircle size={17} /> {error}
        </div>
      )}

      <p className="eval-footnote">
        Agent details, evaluation results and progress are retrieved from
        the ForgeAI backend.
      </p>
    </div>
  );
}
