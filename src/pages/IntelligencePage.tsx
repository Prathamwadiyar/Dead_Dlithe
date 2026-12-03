import { useCallback, useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from 'react';
import ReactMarkdown from 'react-markdown';
import {
  ArrowUp,
  Check,
  Copy,
  Database,
  FileCode2,
  MessageSquarePlus,
  Sparkles,
  Trash2,
} from 'lucide-react';
import { useAtlasStore } from '../store/useAtlasStore';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

interface Citation {
  file_path: string;
  start_line: number;
  end_line: number;
}

interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  model_used?: string;
  citations?: Citation[];
}

interface ConversationSummary {
  id: string;
  title: string;
  created_at: string;
}

export function IntelligencePage() {
  const { repositories, activeRepoId } = useAtlasStore();
  const activeRepo = repositories.find((r) => r.id === activeRepoId) ?? repositories[0];

  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [query, setQuery] = useState('');
  const [mode, setMode] = useState<'auto' | 'lightning' | 'ultra'>('auto');
  const [isLoading, setIsLoading] = useState(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [embedStatus, setEmbedStatus] = useState<{
    chunks_count: number;
    embeddings_count: number;
    ollama_online: boolean;
  } | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  const loadRepoContext = useCallback(async () => {
    if (!activeRepo) return;
    try {
      const [convRes, sugRes, embRes] = await Promise.all([
        fetch(`${API_BASE}/api/repositories/${activeRepo.id}/conversations`),
        fetch(`${API_BASE}/api/repositories/${activeRepo.id}/intelligence/suggestions`),
        fetch(`${API_BASE}/api/repositories/${activeRepo.id}/embeddings/status`),
      ]);
      if (convRes.ok) {
        const d = await convRes.json();
        setConversations(d.conversations || []);
      }
      if (sugRes.ok) {
        const s = await sugRes.json();
        setSuggestions(s.suggestions || []);
      }
      if (embRes.ok) {
        setEmbedStatus(await embRes.json());
      }
    } catch {
      // Backend offline
    }
  }, [activeRepo]);

  useEffect(() => {
    setActiveConvId(null);
    setMessages([]);
    loadRepoContext();
  }, [loadRepoContext]);

  async function selectConversation(convId: string) {
    setActiveConvId(convId);
    try {
      const res = await fetch(`${API_BASE}/api/conversations/${convId}`);
      if (res.ok) {
        const data = await res.json();
        setMessages(data.messages || []);
      }
    } catch {
      // Ignore
    }
  }

  async function deleteConversation(convId: string) {
    await fetch(`${API_BASE}/api/conversations/${convId}`, { method: 'DELETE' }).catch(() => {});
    if (activeConvId === convId) {
      setActiveConvId(null);
      setMessages([]);
    }
    loadRepoContext();
  }

  function handleCopy(id: string, text: string) {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 1800);
  }

  async function handleAsk(e?: FormEvent, overrideQuery?: string) {
    if (e) e.preventDefault();
    const q = (overrideQuery ?? query).trim();
    if (!q || !activeRepo || isLoading) return;

    setQuery('');
    setIsLoading(true);
    setMessages((prev) => [...prev, { id: `tmp-${Date.now()}`, role: 'user', content: q }]);

    try {
      const res = await fetch(`${API_BASE}/api/repositories/${activeRepo.id}/intelligence/ask`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query: q,
          mode,
          conversation_id: activeConvId,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        setActiveConvId(data.conversation_id);
        setMessages((prev) => [
          ...prev,
          {
            id: data.message_id,
            role: 'assistant',
            content: data.answer,
            model_used: data.model_used,
            citations: data.citations || [],
          },
        ]);
        loadRepoContext();
      } else {
        const err = await res.json().catch(() => ({ detail: 'Request failed.' }));
        setMessages((prev) => [
          ...prev,
          {
            id: `err-${Date.now()}`,
            role: 'assistant',
            content: `Error: ${err.detail || 'Failed to get a response from ATLAS Intelligence.'}`,
          },
        ]);
      }
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: 'assistant',
          content: 'Network error: Could not reach the ATLAS backend.',
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  }

  function handleKeyDown(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleAsk();
    }
  }

  if (!activeRepo) {
    return (
      <div className="rounded-xl border border-dashed border-white/[0.12] px-6 py-16 text-center">
        <Sparkles className="mx-auto h-5 w-5 text-zinc-500" />
        <p className="mt-3 text-sm font-medium text-zinc-200">No repository selected</p>
        <p className="mt-1 text-xs text-zinc-500">
          Connect a GitHub repository or upload a ZIP archive to start an AI investigation.
        </p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      {/* Conversations Sidebar */}
      <aside className="space-y-4 lg:col-span-3">
        <button
          type="button"
          onClick={() => {
            setActiveConvId(null);
            setMessages([]);
          }}
          className="flex w-full items-center justify-center gap-2 rounded-lg border border-white/[0.12] bg-white/[0.04] px-3 py-2.5 text-xs font-medium text-white transition-colors hover:bg-white/[0.08]"
        >
          <MessageSquarePlus className="h-3.5 w-3.5 text-[#60a5fa]" />
          <span>New Chat</span>
        </button>

        {embedStatus && (
          <div className="rounded-lg border border-white/[0.08] bg-white/[0.015] p-3 text-[11px] text-zinc-400">
            <div className="flex items-center gap-1.5 font-medium text-zinc-300">
              <Database className="h-3 w-3 text-[#60a5fa]" />
              <span>Hybrid Index</span>
            </div>
            <p className="mt-1 font-mono text-zinc-500">
              {embedStatus.chunks_count} chunks · {embedStatus.embeddings_count} vectors
            </p>
            <p className="mt-0.5 font-mono text-zinc-500">
              Ollama: {embedStatus.ollama_online ? 'Online' : 'Offline (FTS5 active)'}
            </p>
          </div>
        )}

        <div className="space-y-1">
          <p className="px-1 text-[11px] font-medium uppercase tracking-wider text-zinc-500">
            Recent Chats
          </p>
          <div className="max-h-[45vh] space-y-0.5 overflow-y-auto">
            {conversations.length === 0 ? (
              <p className="px-1 py-2 text-xs text-zinc-600">No conversations yet</p>
            ) : (
              conversations.map((c) => (
                <div
                  key={c.id}
                  onClick={() => selectConversation(c.id)}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(e) => e.key === 'Enter' && selectConversation(c.id)}
                  className={`group flex cursor-pointer items-center justify-between rounded-lg px-2.5 py-2 text-xs transition-colors ${
                    activeConvId === c.id
                      ? 'bg-white/[0.08] text-white'
                      : 'text-zinc-400 hover:bg-white/[0.04] hover:text-zinc-200'
                  }`}
                >
                  <span className="truncate">{c.title}</span>
                  <button
                    type="button"
                    aria-label="Delete conversation"
                    onClick={(e) => {
                      e.stopPropagation();
                      deleteConversation(c.id);
                    }}
                    className="opacity-0 group-hover:opacity-100 text-zinc-500 hover:text-zinc-200"
                  >
                    <Trash2 className="h-3 w-3" />
                  </button>
                </div>
              ))
            )}
          </div>
        </div>
      </aside>

      {/* Main Chatbot Container */}
      <section className="flex h-[calc(100vh-8.5rem)] flex-col overflow-hidden rounded-xl border border-white/[0.08] bg-[#0c0d0f] lg:col-span-9">
        {/* Header */}
        <div className="flex shrink-0 items-center justify-between border-b border-white/[0.08] px-5 py-3.5">
          <div className="flex items-center gap-3">
            <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-[#3b82f6]/15 text-[#60a5fa]">
              <Sparkles className="h-3.5 w-3.5" />
            </div>
            <div>
              <h1 className="text-sm font-semibold text-white">ATLAS Intelligence</h1>
              <p className="font-mono text-[11px] text-zinc-500">{activeRepo.fullName}</p>
            </div>
          </div>

          <div className="flex items-center gap-1 rounded-lg border border-white/[0.08] bg-black/40 p-1">
            {(['auto', 'lightning', 'ultra'] as const).map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setMode(m)}
                className={`rounded-md px-2.5 py-1 text-[11px] font-medium capitalize transition-colors ${
                  mode === m ? 'bg-white/[0.1] text-white' : 'text-zinc-500 hover:text-zinc-300'
                }`}
              >
                {m}
              </button>
            ))}
          </div>
        </div>

        {/* Scrollable Messages */}
        <div className="flex-1 space-y-6 overflow-y-auto p-5">
          {messages.length === 0 ? (
            <div className="flex h-full flex-col justify-center space-y-5 py-6">
              <div className="text-center">
                <p className="text-sm font-medium text-white">Ask anything about {activeRepo.name}</p>
                <p className="mt-1 text-xs text-zinc-500">
                  Grounded in your repository&apos;s source code, symbols, and dependency graph.
                </p>
              </div>
              <div className="mx-auto grid w-full max-w-2xl grid-cols-1 gap-2.5 sm:grid-cols-2">
                {suggestions.map((s) => (
                  <button
                    key={s}
                    type="button"
                    onClick={() => handleAsk(undefined, s)}
                    className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-3.5 text-left text-xs leading-relaxed text-zinc-300 transition-colors hover:border-white/[0.18] hover:bg-white/[0.04] hover:text-white"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) =>
              msg.role === 'user' ? (
                <div key={msg.id} className="flex justify-end">
                  <div className="max-w-[80%] rounded-2xl rounded-tr-sm border border-[#3b82f6]/30 bg-[#3b82f6]/15 px-4 py-2.5 text-sm text-white">
                    {msg.content}
                  </div>
                </div>
              ) : (
                <div key={msg.id} className="flex items-start gap-3">
                  <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-white/[0.1] bg-white/[0.04] text-[#60a5fa]">
                    <Sparkles className="h-3.5 w-3.5" />
                  </div>
                  <div className="min-w-0 flex-1 space-y-2">
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-medium text-zinc-300">ATLAS</span>
                        {msg.model_used && (
                          <span className="rounded bg-white/[0.05] px-1.5 py-0.5 font-mono text-[10px] text-zinc-400">
                            {msg.model_used}
                          </span>
                        )}
                      </div>
                      <button
                        type="button"
                        onClick={() => handleCopy(msg.id, msg.content)}
                        title="Copy response"
                        className="inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[11px] text-zinc-500 transition-colors hover:bg-white/[0.06] hover:text-zinc-200"
                      >
                        {copiedId === msg.id ? (
                          <>
                            <Check className="h-3 w-3 text-emerald-400" />
                            <span className="text-emerald-400">Copied</span>
                          </>
                        ) : (
                          <>
                            <Copy className="h-3 w-3" />
                            <span>Copy</span>
                          </>
                        )}
                      </button>
                    </div>

                    <div className="prose prose-invert prose-sm max-w-none text-sm leading-relaxed text-zinc-200 [&_h1]:text-base [&_h1]:font-semibold [&_h1]:text-white [&_h2]:mt-4 [&_h2]:mb-2 [&_h2]:text-sm [&_h2]:font-semibold [&_h2]:text-white [&_h3]:mt-3 [&_h3]:text-xs [&_h3]:font-semibold [&_h3]:text-zinc-100 [&_strong]:font-semibold [&_strong]:text-white [&_code]:rounded [&_code]:bg-white/[0.08] [&_code]:px-1.5 [&_code]:py-0.5 [&_code]:font-mono [&_code]:text-xs [&_code]:text-[#93c5fd] [&_ul]:my-2 [&_ul]:list-disc [&_ul]:pl-5 [&_ol]:my-2 [&_ol]:list-decimal [&_ol]:pl-5 [&_li]:my-1 [&_p]:my-2">
                      <ReactMarkdown>{msg.content}</ReactMarkdown>
                    </div>

                    {msg.citations && msg.citations.length > 0 && (
                      <div className="flex flex-wrap gap-1.5 pt-2">
                        {msg.citations.map((cit, i) => (
                          <span
                            key={`${cit.file_path}-${cit.start_line}-${i}`}
                            className="inline-flex items-center gap-1.5 rounded-md border border-white/[0.08] bg-white/[0.02] px-2 py-1 font-mono text-[11px] text-zinc-300"
                          >
                            <FileCode2 className="h-3 w-3 text-[#60a5fa]" />
                            <span>
                              {cit.file_path}:{cit.start_line}-{cit.end_line}
                            </span>
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              )
            )
          )}

          {isLoading && (
            <div className="flex items-center gap-3">
              <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-white/[0.1] bg-white/[0.04] text-[#60a5fa]">
                <Sparkles className="h-3.5 w-3.5 animate-pulse" />
              </div>
              <span className="font-mono text-xs text-zinc-400">
                ATLAS is retrieving code &amp; reasoning...
              </span>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Pinned Composer */}
        <form
          onSubmit={(e) => handleAsk(e)}
          className="shrink-0 border-t border-white/[0.08] bg-[#0a0b0d] p-3.5"
        >
          <div className="flex items-end gap-2 rounded-xl border border-white/[0.1] bg-[#111216] px-3 py-2 focus-within:border-[#3b82f6]/60">
            <textarea
              rows={1}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Ask about architecture, functions, bugs, or data flow... (Enter to send, Shift+Enter for new line)"
              className="max-h-32 flex-1 resize-none bg-transparent py-1 text-sm text-white placeholder-zinc-500 focus:outline-none"
            />
            <button
              type="submit"
              disabled={isLoading || !query.trim()}
              aria-label="Send question"
              className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-white text-black transition-opacity hover:opacity-90 disabled:opacity-35"
            >
              <ArrowUp className="h-4 w-4" />
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}
