import { useState, useRef, useEffect } from "react";
import { isAxiosError } from "axios";
import { motion, AnimatePresence } from "framer-motion";
import * as ReactMarkdownModule from "react-markdown";
const ReactMarkdown = ReactMarkdownModule.default || ReactMarkdownModule;

import { Icon } from "@/components/icons";
import { chatService } from "@/services/chat";
import type { ChatMessage } from "@/types";

const GREETING =
  "Hello! I am **UniPrism AI** — your personal college admissions counselor. " +
  "Ask me anything about essays, SAT, scholarships, or university selection.";

const SUGGESTED_QUESTIONS = [
  "How do I write a strong Common App essay?",
  "What SAT score do I need for MIT?",
  "How can I find scholarships for international students?",
];

const FEEDBACK_REASONS = [
  "Inaccurate or misleading information",
  "Too long / Too short",
  "Doesn't answer my question",
  "Unprofessional tone",
  "Other",
];

const loadHistory = (): ChatMessage[] => {
  try {
    const saved = localStorage.getItem("uniprism-chat-history");
    if (saved) {
      const parsed = JSON.parse(saved);
      if (parsed.length > 0) return parsed;
    }
  } catch (error: unknown) { void error; }
  return [{ role: "assistant", content: GREETING }];
};

/** The backend only uses the last 10 turns as context (and accepts at most 20). */
const HISTORY_LIMIT = 10;
const HISTORY_CONTENT_MAX = 2000;

/** Recent real turns only: no greeting, no local error bubbles, clipped to the API limit. */
function buildHistory(messages: ChatMessage[]): ChatMessage[] {
  return messages
    .filter((m) => m.content.trim() && m.content !== GREETING && !m.content.startsWith("**Error:**"))
    .slice(-HISTORY_LIMIT)
    .map((m) => ({ role: m.role, content: m.content.slice(0, HISTORY_CONTENT_MAX) }));
}

export default function AIChat() {
  const [messages, setMessages] = useState<ChatMessage[]>(loadHistory);
  const [input, setInput] = useState("");
  const [isTyping, setIsTyping] = useState(false);
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null);
  
  // Feedback (Yoqdi/Yoqmadi) uchun statelar
  const [likedMessages, setLikedMessages] = useState<Record<number, boolean>>({});
  const [dislikedMessages, setDislikedMessages] = useState<Record<number, boolean>>({});
  const [showFeedbackModal, setShowFeedbackModal] = useState<number | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    localStorage.setItem("uniprism-chat-history", JSON.stringify(messages));
  }, [messages, isTyping]);

  const send = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || isTyping) return;

    const userMessage: ChatMessage = { role: "user", content: trimmed };
    const newMessages = [...messages, userMessage];
    setMessages(newMessages);
    setInput("");
    setIsTyping(true);

    try {
      const history = buildHistory(newMessages.slice(0, -1));

      const res = await chatService.send({ message: trimmed, history });
      setMessages((m) => [...m, { role: "assistant", content: res.reply }]);
    } catch (err: unknown) {
      let errorMessage = "An error occurred. Please try again.";
      const detail = isAxiosError<{ detail?: unknown }>(err) ? err.response?.data?.detail : undefined;
      if (detail) {
        errorMessage = Array.isArray(detail)
          ? "Message format is invalid. Please write shorter."
          : String(detail);
      } else if (err instanceof Error && err.message) {
        errorMessage = err.message;
      }
      setMessages((m) => [...m, { role: "assistant", content: `**Error:** ${errorMessage}` }]);
    } finally {
      setIsTyping(false);
    }
  };

  const clearChat = () => {
    setMessages([{ role: "assistant", content: GREETING }]);
    localStorage.removeItem("uniprism-chat-history");
    setLikedMessages({});
    setDislikedMessages({});
  };

  const copyToClipboard = (text: string, index: number) => {
    navigator.clipboard.writeText(text);
    setCopiedIndex(index);
    setTimeout(() => setCopiedIndex(null), 2000);
  };

  const handleEdit = (index: number) => {
    const msg = messages[index];
    if (msg.role === "user") {
      setMessages(messages.slice(0, index));
      setInput(msg.content);
      inputRef.current?.focus();
    }
  };

  const handleRegenerate = (index: number) => {
    const prevUserMsg = messages.slice(0, index).reverse().find(m => m.role === "user");
    if (prevUserMsg) {
      setMessages(messages.slice(0, index));
      send(prevUserMsg.content);
    }
  };

  const handleLike = (index: number) => {
    setLikedMessages(prev => ({ ...prev, [index]: !prev[index] }));
    setDislikedMessages(prev => ({ ...prev, [index]: false })); // Yoqmadini o'chirish
    // Bu yerda backendga yuborish mumkin (keyinchalik)
  };

  const handleDislikeClick = (index: number) => {
    setDislikedMessages(prev => ({ ...prev, [index]: true }));
    setLikedMessages(prev => ({ ...prev, [index]: false }));
    setShowFeedbackModal(index);
  };

  const submitFeedback = async (reason: string) => {
    setShowFeedbackModal(null);
    // Backendga feedback yuborish (hozircha faqat console)
    console.warn(`[Feedback] Message ${showFeedbackModal} disliked: ${reason}`);
    // Bu yerda AI keyingi safar yaxshiroq javob berishi uchun back-endga yuboriladi
  };

  return (
    <div className="flex h-full flex-col bg-surface-primary relative">
      
      {/* HEADER QISMI */}
      <div className="flex shrink-0 items-center justify-between border-b border-border bg-surface-elevated px-4 py-3">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-full bg-accent-soft text-accent">
            <Icon name="ai" size={18} strokeWidth={1.75} />
          </div>
          <div>
            <p className="text-sm font-bold text-content-primary">UniPrism AI</p>
            <p className="flex items-center gap-1 text-[11px] font-medium text-success">
              <span className="h-1.5 w-1.5 rounded-full bg-success animate-pulse"></span>
              Online · Admissions helper
            </p>
          </div>
        </div>
        
        {messages.length > 1 && (
          <button
            onClick={clearChat}
            className="flex items-center gap-1.5 rounded-lg border border-border bg-surface-subtle px-2.5 py-1.5 text-[11px] font-medium text-content-muted transition-colors hover:border-danger/30 hover:bg-danger/10 hover:text-danger"
            title="Clear Chat History"
          >
            <Icon name="delete" size={12} />
            <span>Clear</span>
          </button>
        )}
      </div>

      {/* XABARLAR SCROLL QISMI */}
      <div className="flex-1 overflow-y-auto px-3 py-4">
        <div className="mx-auto flex max-w-3xl flex-col gap-6">
          <AnimatePresence initial={false}>
            {messages.map((msg, idx) => (
              <motion.div
                key={idx}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className={`group flex w-full ${msg.role === "user" ? "justify-end" : "justify-start"}`}
              >
                <div className={`flex max-w-[85%] gap-3 ${msg.role === "user" ? "flex-row-reverse" : "flex-row"}`}>
                  
                  {msg.role === "assistant" && (
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-accent-soft text-accent mt-1">
                      <Icon name="ai" size={16} strokeWidth={2} />
                    </div>
                  )}

                  <div className="flex flex-col">
                    <div
                      className={`relative rounded-2xl px-4 py-3 text-[13px] shadow-sm ${
                        msg.role === "user"
                          ? "bg-accent text-white rounded-tr-sm"
                          : "border border-border bg-surface-elevated text-content-primary rounded-tl-sm"
                      }`}
                    >
                      {msg.role === "assistant" ? (
                        <div className="prose prose-sm dark:prose-invert max-w-none leading-relaxed text-[13px]">
                          <ReactMarkdown>{msg.content}</ReactMarkdown>
                        </div>
                      ) : (
                        msg.content
                      )}
                    </div>

                    <div className={`mt-1.5 flex items-center gap-1.5 opacity-0 transition-opacity duration-200 group-hover:opacity-100 ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
                      {msg.role === "assistant" ? (
                        <>
                          {/* LIKE BUTTON (Tanlanganda ko'k bo'ladi) */}
                          <button 
                            onClick={() => handleLike(idx)} 
                            title="Helpful" 
                            className={`rounded-lg p-1.5 transition-colors ${likedMessages[idx] ? "bg-blue-500/20 text-blue-500" : "text-content-faint hover:bg-surface-subtle hover:text-accent"}`}
                          >
                            <svg width="14" height="14" viewBox="0 0 24 24" fill={likedMessages[idx] ? "currentColor" : "none"} stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3zM7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3"></path></svg>
                          </button>
                          
                          {/* DISLIKE BUTTON (Tanlanganda qizil bo'ladi va modal ochadi) */}
                          <button 
                            onClick={() => handleDislikeClick(idx)} 
                            title="Not helpful" 
                            className={`rounded-lg p-1.5 transition-colors ${dislikedMessages[idx] ? "bg-danger/20 text-danger" : "text-content-faint hover:bg-surface-subtle hover:text-danger"}`}
                          >
                            <svg width="14" height="14" viewBox="0 0 24 24" fill={dislikedMessages[idx] ? "currentColor" : "none"} stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M10 15v4a3 3 0 0 0 3 3l4-9V2H5.72a2 2 0 0 0-2 1.7l-1.38 9a2 2 0 0 0 2 2.3zm7-13h3a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2h-3"></path></svg>
                          </button>
                          
                          <button onClick={() => handleRegenerate(idx)} title="Regenerate" className="rounded-lg p-1.5 text-content-faint hover:bg-surface-subtle hover:text-accent">
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"></path><path d="M3 3v5h5"></path></svg>
                          </button>
                          
                          <button onClick={() => copyToClipboard(msg.content, idx)} title="Copy" className="rounded-lg p-1.5 text-content-faint hover:bg-surface-subtle hover:text-accent">
                            {copiedIndex === idx ? (
                              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-success"><polyline points="20 6 9 17 4 12"></polyline></svg>
                            ) : (
                              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg>
                            )}
                          </button>
                        </>
                      ) : (
                        <>
                          <button onClick={() => handleEdit(idx)} title="Edit" className="rounded-lg p-1.5 text-content-faint hover:bg-surface-subtle hover:text-accent">
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"></path><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"></path></svg>
                          </button>
                          <button onClick={() => copyToClipboard(msg.content, idx)} title="Copy" className="rounded-lg p-1.5 text-content-faint hover:bg-surface-subtle hover:text-accent">
                            {copiedIndex === idx ? (
                              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-success"><polyline points="20 6 9 17 4 12"></polyline></svg>
                            ) : (
                              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg>
                            )}
                          </button>
                        </>
                      )}
                    </div>
                  </div>
                </div>
              </motion.div>
            ))}
          </AnimatePresence>

          {isTyping && (
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex justify-start">
              <div className="flex max-w-[85%] gap-3">
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-accent-soft text-accent mt-1">
                  <Icon name="ai" size={16} strokeWidth={2} />
                </div>
                <div className="flex items-center gap-1.5 rounded-2xl rounded-tl-sm border border-border bg-surface-elevated px-4 py-3 shadow-sm">
                  {[0, 1, 2].map((i) => (
                    <motion.span
                      key={i}
                      className="h-2 w-2 rounded-full bg-content-muted"
                      animate={{ opacity: [0.3, 1, 0.3] }}
                      transition={{ duration: 1, repeat: Infinity, delay: i * 0.2 }}
                    />
                  ))}
                </div>
              </div>
            </motion.div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* INPUT QISMI */}
      <div className="flex shrink-0 flex-col border-t border-border bg-surface-elevated px-3 py-3 pb-6">
        <div className="mx-auto w-full max-w-3xl">
          {messages.length <= 1 && (
            <div className="mb-3 flex flex-wrap gap-2">
              {SUGGESTED_QUESTIONS.map((q) => (
                <button
                  key={q}
                  type="button"
                  onClick={() => send(q)}
                  className="rounded-full border border-border bg-surface-subtle px-3 py-1.5 text-[11px] text-content-muted transition-colors hover:border-accent/40 hover:text-content-primary"
                >
                  {q}
                </button>
              ))}
            </div>
          )}

          <div className="relative flex items-end gap-2 rounded-3xl border border-border bg-surface-subtle p-1 focus-within:border-accent/40 focus-within:ring-1 focus-within:ring-accent/20">
            <textarea
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  send(input);
                }
              }}
              placeholder="Ask about admissions, essays, SAT..."
              rows={1}
              className="max-h-32 flex-1 resize-none bg-transparent px-3 py-2 text-[13px] text-content-primary placeholder:text-content-faint focus:outline-none"
              style={{ minHeight: '40px' }}
            />
            
            <button
              onClick={() => send(input)}
              disabled={!input.trim() || isTyping}
              className="mb-0.5 mr-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-blue-500 text-white transition-all hover:bg-blue-600 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"><line x1="12" y1="19" x2="12" y2="5"></line><polyline points="5 12 12 5 19 12"></polyline></svg>
            </button>
          </div>

          <p className="mt-2 text-center text-[10px] text-content-faint">
            UniPrism AI only answers admissions questions.
          </p>
        </div>
      </div>

      {/* DISLIKE (YOQMADI) MODAL OYNASI */}
      <AnimatePresence>
        {showFeedbackModal !== null && (
          <motion.div 
            initial={{ opacity: 0 }} 
            animate={{ opacity: 1 }} 
            exit={{ opacity: 0 }}
            className="absolute inset-0 z-50 flex items-end justify-center bg-black/50 sm:items-center pb-10 sm:pb-0"
            onClick={() => setShowFeedbackModal(null)}
          >
            <motion.div 
              initial={{ y: "100%" }} 
              animate={{ y: 0 }} 
              exit={{ y: "100%" }}
              transition={{ type: "spring", damping: 25, stiffness: 200 }}
              className="w-full max-w-md rounded-t-2xl bg-surface-elevated p-5 shadow-xl sm:rounded-2xl"
              onClick={(e) => e.stopPropagation()}
            >
              <h3 className="text-base font-semibold text-content-primary">What went wrong?</h3>
              <p className="mt-1 text-xs text-content-muted">Your feedback helps UniPrism AI improve for everyone.</p>
              
              <div className="mt-4 flex flex-col gap-2">
                {FEEDBACK_REASONS.map((reason) => (
                  <button
                    key={reason}
                    onClick={() => submitFeedback(reason)}
                    className="rounded-xl border border-border bg-surface-subtle px-4 py-3 text-left text-sm text-content-primary transition-colors hover:border-danger/30 hover:bg-danger/5"
                  >
                    {reason}
                  </button>
                ))}
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

    </div>
  );
}