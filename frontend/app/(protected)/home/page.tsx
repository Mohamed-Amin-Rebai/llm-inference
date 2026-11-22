"use client";

import { FormEvent, useEffect, useState } from "react";
import { useAuth, UserButton } from "@clerk/nextjs";
import { toast } from "sonner";
import { ChatMessage } from "../../../components/chat-message";

type Message = {
  id: string;
  role: "user" | "assistant";
  content: string;
  created_at: string;
};
type Conversation = { id: string; title: string; updated_at: string };
const backendUrl =
  process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://localhost:8000";

export default function HomePage() {
  const { getToken } = useAuth();
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [selectedId, setSelectedId] = useState<string>();
  const [messages, setMessages] = useState<Message[]>([]);
  const [draft, setDraft] = useState("");
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState("");

  async function request(path: string, init?: RequestInit) {
    const token = await getToken();
    const response = await fetch(`${backendUrl}${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
        ...init?.headers,
      },
    });
    if (!response.ok)
      throw new Error(
        (await response.json().catch(() => null))?.detail ?? "Request failed",
      );
    return response;
  }
  async function selectConversation(id: string) {
    setSelectedId(id);
    setMessages(
      (await (
        await request(`/api/conversations/${id}/messages`)
      ).json()) as Message[],
    );
  }
  useEffect(() => {
    request("/api/conversations")
      .then(async (response) => {
        const data = (await response.json()) as Conversation[];
        setConversations(data);
        if (data[0]) selectConversation(data[0].id);
      })
      .catch((reason: unknown) =>
        setError(
          reason instanceof Error
            ? reason.message
            : "Unable to load conversations",
        ),
      );
  }, []);
  async function startNewChat() {
    try {
      const conversation = (await (
        await request("/api/conversations", {
          method: "POST",
          body: JSON.stringify({ title: "New conversation" }),
        })
      ).json()) as Conversation;
      setConversations((current) => [conversation, ...current]);
      setSelectedId(conversation.id);
      setMessages([]);
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "Unable to create conversation",
      );
    }
  }
  async function renameConversation(conversation: Conversation) {
    const title = window
      .prompt("Conversation name", conversation.title)
      ?.trim();
    if (!title || title === conversation.title) return;
    try {
      const renameRequest = request(`/api/conversations/${conversation.id}`, {
        method: "PATCH",
        body: JSON.stringify({ title }),
      });
      await toast.promise(renameRequest, {
        loading: "Renaming conversation...",
        success: "Conversation renamed",
        error: "Unable to rename conversation",
      });
      setConversations((current) =>
        current.map((item) =>
          item.id === conversation.id ? { ...item, title } : item,
        ),
      );
    } catch (reason) {
      toast.error(reason instanceof Error ? reason.message : "Unable to rename conversation");
      setError(
        reason instanceof Error
          ? reason.message
          : "Unable to rename conversation",
      );
    }
  }
  async function deleteConversation(id: string) {
    if (!window.confirm("Delete this conversation?")) return;
    try {
      const deleteRequest = request(`/api/conversations/${id}`, { method: "DELETE" });
      await toast.promise(deleteRequest, {
        loading: "Deleting conversation...",
        success: "Conversation deleted",
        error: "Unable to delete conversation",
      });
      const remaining = conversations.filter((item) => item.id !== id);
      setConversations(remaining);
      if (selectedId === id) {
        setSelectedId(remaining[0]?.id);
        setMessages([]);
        if (remaining[0]) selectConversation(remaining[0].id);
      }
    } catch (reason) {
      toast.error(reason instanceof Error ? reason.message : "Unable to delete conversation");
      setError(
        reason instanceof Error
          ? reason.message
          : "Unable to delete conversation",
      );
    }
  }
  async function submitMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const content = draft.trim();
    if (!content || isGenerating) return;
    let conversationId = selectedId;
    try {
      if (!conversationId) {
        const conversation = (await (
          await request("/api/conversations", {
            method: "POST",
            body: JSON.stringify({ title: content.slice(0, 48) }),
          })
        ).json()) as Conversation;
        conversationId = conversation.id;
        setSelectedId(conversationId);
        setConversations((current) => [conversation, ...current]);
      }
      const currentMessages = [...messages, { role: "user" as const, content }];
      setMessages((current) => [
        ...current,
        {
          id: `local-${Date.now()}`,
          role: "user",
          content,
          created_at: new Date().toISOString(),
        },
      ]);
      setDraft("");
      setIsGenerating(true);
      setError("");
      const token = await getToken();
      const response = await fetch(`${backendUrl}/api/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          conversation_id: conversationId,
          messages: currentMessages,
        }),
      });
      if (!response.ok || !response.body)
        throw new Error("Chat request failed");
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let assistant = "";
      const assistantId = `assistant-${Date.now()}`;
      setMessages((current) => [
        ...current,
        {
          id: assistantId,
          role: "assistant",
          content: "",
          created_at: new Date().toISOString(),
        },
      ]);
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        assistant += decoder.decode(value, { stream: true });
        setMessages((current) =>
          current.map((item) =>
            item.id === assistantId ? { ...item, content: assistant } : item,
          ),
        );
      }
    } catch (reason) {
      setError(
        reason instanceof Error
          ? reason.message
          : "Unable to reach the chat backend",
      );
    } finally {
      setIsGenerating(false);
    }
  }
  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">S</div>
          <div>
            <p className="eyebrow">AI workspace</p>
            <h1>SmartChat</h1>
          </div>
        </div>
        <button className="new-chat" onClick={startNewChat}>
          <span>+</span> New conversation
        </button>
        <div className="conversation-list">
          <p className="section-label">Conversations</p>
          {conversations.map((conversation) => (
            <div
              className={`conversation ${selectedId === conversation.id ? "active" : ""}`}
              key={conversation.id}
            >
              <button onClick={() => selectConversation(conversation.id)}>
                <span className="conversation-icon">◌</span>
                <span className="conversation-copy">
                  <strong>{conversation.title}</strong>
                  <small>
                    {new Date(conversation.updated_at).toLocaleDateString()}
                  </small>
                </span>
              </button>
              <button
                className="conversation-more"
                aria-label={`Rename ${conversation.title}`}
                onClick={() => renameConversation(conversation)}
              >
                •••
              </button>
              <button
                className="conversation-delete"
                aria-label={`Delete ${conversation.title}`}
                onClick={() => deleteConversation(conversation.id)}
              >
                ×
              </button>
            </div>
          ))}
        </div>
        <div className="sidebar-footer">
          <UserButton afterSignOutUrl="/" />
        </div>
      </aside>
      <section className="workspace">
        <header className="topbar">
          <div>
            <p className="eyebrow">Workspace / Chat</p>
            <h2>
              {conversations.find((item) => item.id === selectedId)?.title ??
                "New conversation"}
            </h2>
          </div>
          <span className="demo-badge">
            <i /> FastAPI + Ollama
          </span>
        </header>
        <div className="chat-column">
          <div className="message-list">
            {error && <p className="error-message">{error}</p>}
            {messages.length === 0 && (
              <div className="empty-state">
                <div className="empty-icon">✦</div>
                <h3>Start a new conversation</h3>
                <p>
                  Explore the model, test prompts, and observe inference
                  behavior.
                </p>
              </div>
            )}
            {messages.map((message) => (
              <ChatMessage
                key={message.id}
                role={message.role}
                content={message.content}
                createdAt={message.created_at}
              />
            ))}
            {isGenerating && (
              <div className="typing">
                <i />
                <i />
                <i />
              </div>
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
                <span className="shortcut">Shift + Enter for a new line</span>
                <button
                  className="send-button"
                  type="submit"
                  disabled={!draft.trim() || isGenerating}
                  aria-label="Send message"
                >
                  ↑
                </button>
              </div>
            </div>
            <p className="composer-note">
              SmartChat can make mistakes. Check important information.
            </p>
          </form>
        </div>
      </section>
    </main>
  );
}
