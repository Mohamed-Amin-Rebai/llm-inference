import { MessageContent } from "./message-content";

type ChatMessageProps = {
  role: "user" | "assistant";
  content: string;
  createdAt: string;
};

export function ChatMessage({ role, content, createdAt }: ChatMessageProps) {
  return (
    <article className={`message ${role}`}>
      <div className={`message-avatar ${role}`}>
        {role === "assistant" ? "S" : "You"}
      </div>
      <div className="message-body">
        <div className="message-meta">
          <strong>{role === "assistant" ? "SmartChat" : "You"}</strong>
          <span>
            {new Date(createdAt).toLocaleTimeString([], {
              hour: "2-digit",
              minute: "2-digit",
            })}
          </span>
        </div>
        <MessageContent content={content} />
      </div>
    </article>
  );
}
