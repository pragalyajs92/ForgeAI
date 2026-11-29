
import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import {
  Bot,
  Send,
  User,
  Sparkles,
  LoaderCircle,
  MessageSquare,
  ShieldCheck,
  ShieldAlert,
  FileText,
  RotateCcw,
  Plug,
  AlertCircle,
  ChevronDown,
} from "lucide-react";

const API = "/api";

async function apiRequest(url, options = {}) {
  const response = await fetch(`${API}${url}`);
  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const detail = data.detail;
    throw new Error(
      typeof detail === "string"
        ? detail
        : detail
          ? JSON.stringify(detail)
          : `Request failed (${response.status})`
    );
  }

  return data;
}

export default function Playground({ createdAgent }) {
  const [agents, setAgents] = useState([]);
  const [agentId, setAgentId] = useState(
    createdAgent?.agent_id || ""
  );
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState([]);
  const [busy, setBusy] = useState(false);
  const [loadingAgents, setLoadingAgents] = useState(true);
  const [error, setError] = useState("");
  const [connection, setConnection] = useState("Checking...");
  const bottomRef = useRef(null);

  const selectedAgent = agents.find(
    (agent) => agent.agent_id === agentId
  );

  useEffect(() => {
    async function loadAgents() {
      try {
        const data = await apiRequest("/agents");
        const availableAgents = data.agents || [];

        setAgents(availableAgents);

        const preferredId = createdAgent?.agent_id;

        if (
          preferredId &&
          availableAgents.some((agent) => agent.agent_id === preferredId)
        ) {
          setAgentId(preferredId);
        } else if (availableAgents.length > 0) {
          setAgentId(availableAgents[0].agent_id);
        }
      } catch (err) {
        setError(err.message || "Unable to load your agents.");
      } finally {
        setLoadingAgents(false);
      }
    }

    loadAgents();
  }, []);

  useEffect(() => {
    apiRequest("/health")
      .then(() => setConnection("Connected"))
      .catch(() => setConnection("Offline"));
  }, []);

  useEffect(() => {
    if (createdAgent?.agent_id) {
      setAgentId(createdAgent.agent_id);
      setAgents((previous) => {
        const exists = previous.some(
          (agent) => agent.agent_id === createdAgent.agent_id
        );

        return exists
          ? previous
          : [
              ...previous,
              {
                agent_id: createdAgent.agent_id,
                agent_name: createdAgent.agent_name,
              },
            ];
      });
    }
  }, [createdAgent]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

  function changeAgent(nextId) {
    setAgentId(nextId);
    setMessages([]);
    setError("");
  }

  async function sendMessage(event) {
    event.preventDefault();

    const question = message.trim();

    if (!question || busy) return;

    if (!agentId) {
      setError("Please select an agent first.");
      return;
    }

    setError("");
    setMessage("");

    setMessages((previous) => [
      ...previous,
      {
        id: Date.now(),
        role: "user",
        content: question,
      },
    ]);

    setBusy(true);

    try {
      const response = await fetch(
        `${API}/agents/${agentId}/chat`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            message: question,
            evaluate_grounding: true,
          }),
        }
      );

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        const detail = data.detail;
        throw new Error(
          typeof detail === "string"
            ? detail
            : detail
              ? JSON.stringify(detail)
              : `Request failed (${response.status})`
        );
      }

      setMessages((previous) => [
        ...previous,
        {
          id: Date.now() + 1,
          role: "assistant",
          content: data.answer || "The agent returned an empty response.",
          sources: Array.isArray(data.sources) ? data.sources : [],
          grounded: data.grounded,
          groundingStatus: data.grounding_status,
          retrievalEmpty: data.retrieval_empty,
          toolExecutions: Array.isArray(data.tool_executions)
            ? data.tool_executions
            : [],
        },
      ]);
    } catch (err) {
      setError(err.message || "Unable to get a response.");
    } finally {
      setBusy(false);
    }
  }

  function clearChat() {
    setMessages([]);
    setError("");
  }

  function renderSource(source, index) {
    const label =
      typeof source === "string"
        ? source
        : source.filename ||
          source.document ||
          source.source ||
          source.file_name ||
          `Source ${index + 1}`;

    return (
      <div className="chat-source" key={index}>
        <FileText size={15} />
        <span>{label}</span>
        {typeof source === "object" && source.page && (
          <small>Page {source.page}</small>
        )}
      </div>
    );
  }

  return (
    <div className="playground-page">
      <div className="playground-heading">
        <div>
          <div className="eyebrow">AGENT PLAYGROUND</div>
          <h1>Chat with your agent</h1>
          <p>
            Ask questions and get answers grounded in your uploaded
            knowledge documents.
          </p>
        </div>

        <button className="playground-clear" onClick={clearChat}>
          <RotateCcw size={16} />
          Clear chat
        </button>
      </div>

      <div className="playground-agent-bar">
        <div className="playground-agent-icon">
          <Bot size={22} />
        </div>

        <div className="playground-agent-info">
          <strong>
            {selectedAgent?.agent_name || "Select an agent"}
          </strong>
          <span>
            {selectedAgent
              ? `Agent ID: ${selectedAgent.agent_id}`
              : "Choose an agent below"}
          </span>
        </div>

        <div className="playground-connection">
          <span
            className={`status-dot ${
              connection === "Connected" ? "online" : ""
            }`}
          />
          Backend {connection}
        </div>
      </div>

      <div className="playground-selector">
        <label htmlFor="agent-selector">Choose an agent</label>

        <div className="playground-select-wrap">
          <select
            id="agent-selector"
            value={agentId}
            onChange={(event) => changeAgent(event.target.value)}
            disabled={loadingAgents || agents.length === 0}
          >
            {loadingAgents && <option value="">Loading agents...</option>}

            {!loadingAgents && agents.length === 0 && (
              <option value="">No generated agents found</option>
            )}

            {agents.map((agent) => (
              <option key={agent.agent_id} value={agent.agent_id}>
                {agent.agent_name}
              </option>
            ))}
          </select>

          <ChevronDown size={18} />
        </div>

        <span>
          Select any previously generated agent. Switching agents clears
          the current conversation.
        </span>
      </div>

      <div className="chat-window">
        {messages.length === 0 ? (
          <div className="chat-empty">
            <div className="chat-empty-icon">
              <MessageSquare size={28} />
            </div>

            <h2>Start a conversation</h2>

            <p>
              {selectedAgent
                ? `You're chatting with ${selectedAgent.agent_name}. Ask a question about its uploaded documents.`
                : "Select an agent above to start chatting."}
            </p>

            <div className="chat-suggestion">
              <Sparkles size={15} />
              <span>
                Ask something that your agent's knowledge documents
                can answer.
              </span>
            </div>
          </div>
        ) : (
          <div className="chat-messages">
            {messages.map((item) => (
              <div
                className={`chat-message ${
                  item.role === "user"
                    ? "user-message"
                    : "assistant-message"
                }`}
                key={item.id}
              >
                <div className="chat-message-avatar">
                  {item.role === "user" ? (
                    <User size={18} />
                  ) : (
                    <Bot size={19} />
                  )}
                </div>

                <div className="chat-message-body">
                  <div className="chat-message-author">
                    {item.role === "user"
                      ? "You"
                      : selectedAgent?.agent_name || "Agent"}
                  </div>

                  <div className="chat-message-content">
                    {item.role === "user" ? (
                      item.content
                    ) : (
                      <ReactMarkdown>{item.content}</ReactMarkdown>
                    )}
                  </div>

                  {item.role === "assistant" && (
                    <div className="chat-grounding">
                      {item.grounded === true ? (
                        <span className="grounding-good">
                          <ShieldCheck size={15} />
                          Grounded
                        </span>
                      ) : item.grounded === false ? (
                        <span className="grounding-warning">
                          <ShieldAlert size={15} />
                          Not grounded
                        </span>
                      ) : (
                        <span className="grounding-neutral">
                          <ShieldAlert size={15} />
                          Grounding not reported
                        </span>
                      )}

                      {item.groundingStatus && (
                        <span className="grounding-detail">
                          {String(item.groundingStatus).replaceAll("_", " ")}
                        </span>
                      )}

                      {item.retrievalEmpty === true && (
                        <span className="grounding-detail">
                          No relevant documents retrieved
                        </span>
                      )}
                    </div>
                  )}

                  {item.sources?.length > 0 && (
                    <div className="chat-sources">
                      <strong>Sources used</strong>
                      {item.sources.map(renderSource)}
                    </div>
                  )}

                  {item.toolExecutions?.length > 0 && (
                    <div className="chat-sources">
                      <strong>Tools used</strong>
                      {item.toolExecutions.map((tool, index) => (
                        <div className="chat-source" key={index}>
                          <Plug size={15} />
                          <span>
                            {typeof tool === "string"
                              ? tool
                              : tool.tool_name || tool.name || "Tool"}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}

            {busy && (
              <div className="chat-message assistant-message">
                <div className="chat-message-avatar">
                  <Bot size={19} />
                </div>

                <div className="chat-message-body">
                  <div className="chat-message-author">
                    {selectedAgent?.agent_name || "Agent"}
                  </div>

                  <div className="chat-thinking">
                    <LoaderCircle className="spin" size={17} />
                    Searching documents and preparing an answer...
                  </div>
                </div>
              </div>
            )}

            <div ref={bottomRef} />
          </div>
        )}
      </div>

      {error && (
        <div className="playground-error">
          <AlertCircle size={17} />
          <span>{error}</span>
        </div>
      )}

      <form className="chat-composer" onSubmit={sendMessage}>
        <textarea
          value={message}
          onChange={(event) => setMessage(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.shiftKey) {
              event.preventDefault();
              sendMessage(event);
            }
          }}
          placeholder="Ask your agent a question..."
          rows={2}
          disabled={busy || !agentId}
        />

        <button
          type="submit"
          disabled={busy || !message.trim() || !agentId}
          aria-label="Send message"
        >
          {busy ? (
            <LoaderCircle className="spin" size={19} />
          ) : (
            <Send size={19} />
          )}
        </button>
      </form>

      <p className="chat-disclaimer">
        <ShieldCheck size={14} />
        Answers and grounding indicators are returned by your selected
        agent. Verify important information against the original documents.
      </p>
    </div>
  );
}
