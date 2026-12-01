
import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion, MotionConfig } from "framer-motion";
import "./styles.css";

const APP_NAME = "Everyday Banking Assistant";

const SUGGESTIONS = [
  {
    icon: "🏦",
    title: "Bank accounts",
    question: "What is the difference between a checking account and a savings account?",
    description: "Understand account types and balances",
  },
  {
    icon: "💳",
    title: "Cards",
    question: "What is the difference between debit and credit cards?",
    description: "Learn how bank cards work",
  },
  {
    icon: "💸",
    title: "Transfers",
    question: "What should I know about bank transfers and their fees?",
    description: "Explore payments and transfer fees",
  },
  {
    icon: "📊",
    title: "Statements",
    question: "What is a bank statement and how do I reconcile it?",
    description: "Understand transactions and statements",
  },
];

const spring = {
  type: "spring",
  stiffness: 280,
  damping: 28,
};

export default function App() {
  const [messages, setMessages] = useState([]);
  const [history, setHistory] = useState([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);

  const endRef = useRef(null);
  const inputRef = useRef(null);
  const chatting = messages.length > 0;

  useEffect(() => {
    endRef.current?.scrollIntoView({
      behavior: "smooth",
      block: "end",
    });
  }, [messages, busy]);

  async function ask(question) {
    if (!question.trim() || busy) return;

    setInput("");

    setMessages((current) => [
      ...current,
      {
        id: crypto.randomUUID(),
        role: "user",
        text: question,
      },
    ]);

    setBusy(true);

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question,
          history,
        }),
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.error || res.statusText);
      }

      setHistory(data.history || []);

      setMessages((current) => [
        ...current,
        {
          id: crypto.randomUUID(),
          role: "bot",
          text: data.answer,
          sources: data.sources || [],
          seconds: data.seconds,
          tools: data.tools || [],
        },
      ]);
    } catch (error) {
      setMessages((current) => [
        ...current,
        {
          id: crypto.randomUUID(),
          role: "bot",
          text: error.message,
          error: true,
        },
      ]);
    } finally {
      setBusy(false);
      inputRef.current?.focus();
    }
  }

  return (
    <MotionConfig reducedMotion="user">
      <div className="app-shell">
        <header className="topbar">
          <a className="brand" href="/" aria-label={APP_NAME}>
            <span className="brand-mark">
              <span className="brand-mark-inner">E</span>
            </span>

            <span className="brand-name">
              Everyday <strong>Banking</strong>
            </span>
          </a>

          <div className="header-status">
            <span className="status-dot" />
            AI Banking Assistant
          </div>
        </header>

        <main className={`main-content ${chatting ? "chatting" : ""}`}>
          {!chatting ? (
            <Welcome onPick={ask} />
          ) : (
            <section className="conversation">
              <div className="conversation-heading">
                <div>
                  <span className="eyebrow">YOUR CONVERSATION</span>
                  <h2>How can I help you?</h2>
                </div>
                <span className="secure-label">🔒 Private session</span>
              </div>

              <AnimatePresence initial={false}>
                {messages.map((message) => (
                  <Message key={message.id} msg={message} />
                ))}

                {busy && <Typing key="typing" />}
              </AnimatePresence>

              <div ref={endRef} />
            </section>
          )}
        </main>

        <div className="composer-area">
          <form
            className="composer"
            onSubmit={(event) => {
              event.preventDefault();
              ask(input);
            }}
          >
            <input
              ref={inputRef}
              value={input}
              onChange={(event) => setInput(event.target.value)}
              placeholder="Ask anything about everyday banking..."
              dir="auto"
              autoFocus
              disabled={busy}
            />

            <motion.button
              type="submit"
              disabled={busy || !input.trim()}
              whileHover={{ scale: 1.03 }}
              whileTap={{ scale: 0.97 }}
              transition={spring}
            >
              <span>Send</span>
              <span className="send-icon">↗</span>
            </motion.button>
          </form>

          <p className="disclaimer">
            AI-generated information. Always confirm important financial
            decisions with your bank.
          </p>
        </div>
      </div>
    </MotionConfig>
  );
}

function Welcome({ onPick }) {
  return (
    <motion.section
      className="welcome"
      initial={{ opacity: 0, y: 18 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ ...spring, delay: 0.1 }}
    >
      <div className="welcome-icon">✦</div>

      <div className="welcome-label">
        YOUR EVERYDAY FINANCIAL COMPANION
      </div>

      <h1>
        Banking made
        <br />
        <span>easier to understand.</span>
      </h1>

      <p className="welcome-description">
        Your personal assistant for everyday banking and accounting.
        Ask questions, understand financial terms, and explore banking
        topics with answers supported by trusted documents.
      </p>

      <div className="suggestion-heading">
        <span>EXPLORE WHAT I CAN HELP WITH</span>
      </div>

      <div className="suggestion-grid">
        {SUGGESTIONS.map((item, index) => (
          <motion.button
            className="suggestion-card"
            key={item.title}
            onClick={() => onPick(item.question)}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ ...spring, delay: 0.15 + index * 0.07 }}
            whileHover={{ y: -4 }}
            whileTap={{ scale: 0.98 }}
          >
            <span className="suggestion-icon">{item.icon}</span>
            <span className="suggestion-title">{item.title}</span>
            <span className="suggestion-description">
              {item.description}
            </span>
            <span className="suggestion-arrow">↗</span>
          </motion.button>
        ))}
      </div>
    </motion.section>
  );
}

function Message({ msg }) {
  const [open, setOpen] = useState(false);
  const isUser = msg.role === "user";

  return (
    <motion.article
      layout
      className={`message-row ${isUser ? "user-row" : "bot-row"}`}
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={spring}
    >
      {!isUser && (
        <div className="assistant-avatar">E</div>
      )}

      <div className={`message-bubble ${isUser ? "user-bubble" : "bot-bubble"} ${msg.error ? "error-bubble" : ""}`}>
        <div className="message-text" dir="auto">
          {msg.text}
        </div>

        {msg.sources?.length > 0 && (
          <div className="sources">
            <button
              className="source-toggle"
              onClick={() => setOpen((value) => !value)}
              aria-expanded={open}
            >
              <span>📚</span>
              <span>References ({msg.sources.length})</span>
              <span className={`source-chevron ${open ? "expanded" : ""}`}>
                ⌄
              </span>
            </button>

            <AnimatePresence initial={false}>
              {open && (
                <motion.div
                  className="source-list"
                  initial={{ height: 0, opacity: 0 }}
                  animate={{ height: "auto", opacity: 1 }}
                  exit={{ height: 0, opacity: 0 }}
                  transition={{ duration: 0.25 }}
                >
                  {msg.sources.map((source, index) => (
                    <div className="source-card" key={source.id || index}>
                      <div className="source-card-heading">
                        <span className="source-number">
                          {String(index + 1).padStart(2, "0")}
                        </span>
                        <strong>{source.id}</strong>
                      </div>
                      <p dir="auto">{source.text}</p>
                    </div>
                  ))}
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        )}

        {msg.seconds !== undefined && (
          <div className="message-meta">
            {msg.seconds}s
            {msg.tools?.length
              ? ` · ${msg.tools.join(", ")}`
              : ""}
          </div>
        )}
      </div>
    </motion.article>
  );
}

function Typing() {
  return (
    <motion.div
      className="message-row bot-row"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0 }}
    >
      <div className="assistant-avatar">E</div>

      <div className="typing-bubble">
        <span />
        <span />
        <span />
        <small>Finding the right information...</small>
      </div>
    </motion.div>
  );
}
