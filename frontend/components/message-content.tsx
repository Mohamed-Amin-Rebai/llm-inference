"use client";

import { Fragment, ReactNode } from "react";
import { toast } from "sonner";

type MessageContentProps = {
  content: string;
};

function renderInline(text: string): ReactNode[] {
  return text.split(/(`[^`]+`)/g).map((part, index) =>
    part.startsWith("`") && part.endsWith("`") ? (
      <code className="inline-code" key={index}>{part.slice(1, -1)}</code>
    ) : (
      <Fragment key={index}>{part}</Fragment>
    ),
  );
}

function CodeBlock({ language, code }: { language: string; code: string }) {
  async function copyCode() {
    try {
      await navigator.clipboard.writeText(code);
      toast.success("Code copied");
    } catch {
      toast.error("Unable to copy code");
    }
  }

  return (
    <div className="code-block">
      <div className="code-header">
        <span>{language || "code"}</span>
        <button type="button" onClick={copyCode} aria-label="Copy code">
          <span aria-hidden="true">▣</span> Copy
        </button>
      </div>
      <pre><code>{code}</code></pre>
    </div>
  );
}

export function MessageContent({ content }: MessageContentProps) {
  const sections = content.split(/```([\w+-]*)\n?([\s\S]*?)```/g);
  const rendered: ReactNode[] = [];

  for (let index = 0; index < sections.length; index += 3) {
    const text = sections[index];
    if (text) {
      rendered.push(
        <span className="message-text" key={`text-${index}`}>
          {text.split(/\n{2,}/).map((paragraph, paragraphIndex) => (
            <span className="message-paragraph" key={paragraphIndex}>
              {renderInline(paragraph)}
            </span>
          ))}
        </span>,
      );
    }
    if (sections[index + 2] !== undefined) {
      rendered.push(
        <CodeBlock
          key={`code-${index}`}
          language={sections[index + 1]}
          code={sections[index + 2].replace(/\n$/, "")}
        />,
      );
    }
  }

  return <div className="message-content">{rendered}</div>;
}
