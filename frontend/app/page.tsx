"use client";

import { FormEvent, useState } from "react";

type Message = {
  id: number;
  role: "user" | "assistant";
  content: string;
  time: string;
};

const backendUrl = process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://localhost:8000";

const initialMessages: Message[] = [
  {
    id: 1,
    role: "assistant",
    content:
      "Welcome to the LFM inference lab. I am running in demo mode for now. Ask me something and this interface will simulate a streamed response.",
    time: "09:41"
  }
];

const conversations = [
  { title: "Welcome to the lab", date: "Today" },
  { title: "Serving architecture notes", date: "Yesterday" },
  { title: "Benchmarking strategy", date: "Oct 28" }
];

export default function Home() {
  const [messages, setMessages] = useState(initialMessages);
  const [draft, setDraft] = useState("");
  const [isGenerating, setIsGenerating] = useState(false);

  async function submitMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = draft.trim();

    if (!content || isGenerating) {
      return;
    }

    const now = new Date();
    const time = now.toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
      hour12: false
    });
    const userId = Date.now();
    const assistantId = userId + 1;

    setMessages((current) => [
      ...current,
      { id: userId, role: "user", content, time },
      { id: assistantId, role: "assistant", content: "", time }
    ]);
    setDraft("");
    setIsGenerating(true);

    try {
      const response = await fetch(`${backendUrl}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          messages: [...messages, { role: "user", content }]
            .filter((message) => message.content)
            .map(({ role, content: messageContent }) => ({ role, content: messageContent }))
        })
      });

      if (!response.ok || !response.body) {
        let detail = `Chat request failed (${response.status})`;
        try {
          const errorBody = (await response.json()) as { detail?: string };
          if (errorBody.detail) detail = errorBody.detail;
        } catch {
          // Keep the HTTP status when the backend did not return JSON.
        }
        throw new Error(detail);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        const chunk = decoder.decode(value, { stream: true });
        setMessages((current) =>
          current.map((message) =>
            message.id === assistantId
              ? { ...message, content: message.content + chunk }
              : message
          )
        );
      }
    } catch (error) {
      setMessages((current) =>
        current.map((message) =>
          message.id === assistantId
            ? {
                ...message,
                content:
                  error instanceof Error
                    ? `Unable to reach the chat backend: ${error.message}`
                    : "Unable to reach the chat backend."
              }
            : message
        )
      );
    } finally {
      setIsGenerating(false);
    }
  }

  function startNewChat() {
    setMessages([]);
    setDraft("");
  }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">L</div>
          <div>
            <p className="eyebrow">Inference lab</p>
            <h1>LFM Chat</h1>
          </div>
        </div>

        <button className="new-chat" onClick={startNewChat}>
          <span>+</span> New conversation
        </button>

        <div className="conversation-list">
          <p className="section-label">Recent conversations</p>
          {conversations.map((conversation, index) => (
            <button className={`conversation ${index === 0 ? "active" : ""}`} key={conversation.title}>
              <span className="conversation-icon">◌</span>
              <span className="conversation-copy">
                <strong>{conversation.title}</strong>
                <small>{conversation.date}</small>
              </span>
              <span className="conversation-more">•••</span>
            </button>
          ))}
        </div>

        <div className="sidebar-footer">
          <div className="profile">
            <div className="avatar">MA</div>
            <div>
              <strong>Developer</strong>
              <small>Local workspace</small>
            </div>
            <span className="settings">⚙</span>
          </div>
        </div>
      </aside>

      <section className="workspace">
        <header className="topbar">
          <div>
            <p className="eyebrow">Workspace / Chat</p>
            <h2>Local inference session</h2>
          </div>
          <div className="topbar-actions">
            <span className="demo-badge"><i /> FastAPI + Ollama</span>
            <button className="icon-button" aria-label="More options">•••</button>
          </div>
        </header>

        <div className="workspace-grid">
          <div className="chat-column">
            <div className="message-list">
              {messages.length === 0 && (
                <div className="empty-state">
                  <div className="empty-icon">✦</div>
                  <h3>Start a new conversation</h3>
                  <p>Explore the model, test prompts, and observe inference behavior.</p>
                </div>
              )}
              {messages.map((message) => (
                <article className={`message ${message.role}`} key={message.id}>
                  <div className={`message-avatar ${message.role}`}>
                    {message.role === "assistant" ? "L" : "MA"}
                  </div>
                  <div className="message-body">
                    <div className="message-meta">
                      <strong>{message.role === "assistant" ? "LFM Assistant" : "You"}</strong>
                      <span>{message.time}</span>
                    </div>
                    <p>{message.content}</p>
                    {message.role === "assistant" && (
                      <div className="message-tools">
                        <button aria-label="Copy response">▣</button>
                        <button aria-label="Regenerate response">↻</button>
                        <span>Generated locally</span>
                      </div>
                    )}
                  </div>
                </article>
              ))}
              {isGenerating && (
                <article className="message assistant">
                  <div className="message-avatar assistant">L</div>
                  <div className="message-body">
                    <div className="message-meta"><strong>LFM Assistant</strong><span>now</span></div>
                    <div className="typing"><i /><i /><i /></div>
                  </div>
                </article>
              )}
            </div>

            <form className="composer-wrap" onSubmit={submitMessage}>
              <div className="composer">
                <textarea
                  aria-label="Message"
                  placeholder="Message the model..."
                  value={draft}
                  onChange={(event) => setDraft(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" && !event.shiftKey) {
                      event.preventDefault();
                      event.currentTarget.form?.requestSubmit();
                    }
                  }}
                  rows={1}
                />
                <div className="composer-actions">
                  <button type="button" className="attach-button" aria-label="Attach file">⌕</button>
                  <span className="shortcut">Shift + Enter for new line</span>
                  <button className="send-button" type="submit" disabled={!draft.trim() || isGenerating} aria-label="Send message">↑</button>
                </div>
              </div>
              <p className="composer-note">LFM Chat can make mistakes. Check important information.</p>
            </form>
          </div>

          <aside className="details-panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">Runtime</p>
                <h3>Model details</h3>
              </div>
              <span className="online-dot" />
            </div>

            <div className="model-card">
              <div className="model-icon">L</div>
              <div>
                <strong>LFM2.5-2.6B</strong>
                <span>LiquidAI</span>
              </div>
              <span className="ready-pill">Ready</span>
            </div>

            <div className="detail-group">
              <div className="detail-row"><span>Provider</span><strong>Ollama</strong></div>
              <div className="detail-row"><span>Quantization</span><strong>Q4_K_M</strong></div>
              <div className="detail-row"><span>Context window</span><strong>32,768 tokens</strong></div>
              <div className="detail-row"><span>Temperature</span><strong>0.70</strong></div>
            </div>

            <div className="metrics-card">
              <p className="section-label">Latest inference</p>
              <div className="metric-grid">
                <div><strong>0.42s</strong><span>First token</span></div>
                <div><strong>38.4</strong><span>Tokens / sec</span></div>
                <div><strong>1,204</strong><span>Tokens used</span></div>
                <div><strong>24%</strong><span>Context used</span></div>
              </div>
            </div>

            <div className="connection-card">
              <div className="connection-heading"><span className="status-dot" /> Backend connection</div>
              <p>FastAPI streaming enabled</p>
              <small>Switch to Kubernetes runtime when deployed.</small>
            </div>
          </aside>
        </div>
      </section>
    </main>
  );
}
