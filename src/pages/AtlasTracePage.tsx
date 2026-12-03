import { useEffect, useState, type FormEvent } from 'react';
import { ArrowDown, ArrowUp, FileCode2, Waypoints } from 'lucide-react';
import { useAtlasStore } from '../store/useAtlasStore';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

interface TraceStepItem {
  id: string;
  step_number: number;
  element_name: string;
  element_type: string;
  file_path: string;
  start_line: number;
  end_line: number;
  relationship_to_prev: string | null;
  explanation: string;
  resolution_status: string;
}

interface TraceInvestigation {
  id: string;
  title: string;
  overview: string;
  inference_mode: string;
  steps: TraceStepItem[];
}

export function AtlasTracePage() {
  const { repositories, activeRepoId } = useAtlasStore();
  const activeRepo = repositories.find((r) => r.id === activeRepoId) ?? repositories[0];

  const [query, setQuery] = useState('');
  const [investigation, setInvestigation] = useState<TraceInvestigation | null>(null);
  const [history, setHistory] = useState<{ id: string; title: string }[]>([]);
  const [isLoading, setIsLoading] = useState(false);

  useEffect(() => {
    if (!activeRepo) return;
    fetch(`${API_BASE}/api/repositories/${activeRepo.id}/trace/history`)
      .then((r) => (r.ok ? r.json() : null))
      .then((d) => setHistory(d?.investigations || []))
      .catch(() => {});
  }, [activeRepo]);

  async function handleTrace(e: FormEvent) {
    e.preventDefault();
    if (!query.trim() || !activeRepo || isLoading) return;
    setIsLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/repositories/${activeRepo.id}/trace/investigate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: query.trim() }),
      });
      if (res.ok) {
        const data = await res.json();
        setInvestigation(data);
        setHistory((prev) => [{ id: data.id, title: data.title }, ...prev]);
      }
    } finally {
      setIsLoading(false);
    }
  }

  async function loadInvestigation(id: string) {
    if (!activeRepo) return;
    const res = await fetch(`${API_BASE}/api/repositories/${activeRepo.id}/trace/${id}`);
    if (res.ok) setInvestigation(await res.json());
  }

  if (!activeRepo) {
    return (
      <div className="rounded-xl border border-dashed border-white/[0.12] px-6 py-16 text-center">
        <Waypoints className="mx-auto h-5 w-5 text-zinc-500" />
        <p className="mt-3 text-sm font-medium text-zinc-200">No repository selected</p>
        <p className="mt-1 text-xs text-zinc-500">Connect a repository to trace feature execution flows.</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-2 border-b border-white/[0.08] pb-5 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-lg font-semibold tracking-tight text-white">ATLAS Trace</h1>
          <p className="font-mono text-xs text-zinc-500">
            {activeRepo.fullName} · Static Execution-Flow Inference
          </p>
        </div>
        <span className="w-fit rounded-full border border-white/[0.1] bg-white/[0.03] px-3 py-1 font-mono text-[10px] text-zinc-400">
          Static Inference (Not Runtime)
        </span>
      </div>

      <form onSubmit={handleTrace} className="flex items-center gap-2 rounded-xl border border-white/[0.1] bg-[#0c0d0f] p-2.5">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Trace a feature flow (e.g. 'Trace authentication from login route to database')..."
          className="flex-1 bg-transparent px-2 text-sm text-white placeholder-zinc-500 focus:outline-none"
        />
        <button
          type="submit"
          disabled={isLoading || !query.trim()}
          className="inline-flex items-center gap-1.5 rounded-lg bg-white px-4 py-2 text-xs font-semibold text-black transition-opacity hover:opacity-90 disabled:opacity-40"
        >
          <span>{isLoading ? 'Tracing...' : 'Trace Flow'}</span>
          <ArrowUp className="h-3.5 w-3.5" />
        </button>
      </form>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <aside className="space-y-2 lg:col-span-3">
          <p className="text-[11px] font-medium uppercase tracking-wider text-zinc-500">
            Trace History
          </p>
          {history.length === 0 ? (
            <p className="text-xs text-zinc-600">No traces yet</p>
          ) : (
            history.map((h) => (
              <button
                key={h.id}
                type="button"
                onClick={() => loadInvestigation(h.id)}
                className="block w-full truncate rounded-lg px-2.5 py-2 text-left text-xs text-zinc-400 transition-colors hover:bg-white/[0.04] hover:text-white"
              >
                {h.title}
              </button>
            ))
          )}
        </aside>

        <section className="space-y-4 lg:col-span-9">
          {!investigation ? (
            <div className="rounded-xl border border-white/[0.08] bg-[#0c0d0f] p-10 text-center text-xs text-zinc-500">
              Enter a feature or operation above to reconstruct its statically inferred execution path.
            </div>
          ) : (
            <div className="space-y-4">
              <div className="rounded-xl border border-white/[0.08] bg-[#0c0d0f] p-5">
                <h2 className="text-sm font-semibold text-white">{investigation.title}</h2>
                <p className="mt-1 text-xs text-zinc-400">{investigation.overview}</p>
              </div>

              <div className="space-y-2">
                {investigation.steps.map((step, idx) => (
                  <div key={step.id} className="space-y-2">
                    {idx > 0 && (
                      <div className="flex items-center gap-2 pl-5 text-[11px] text-zinc-500">
                        <ArrowDown className="h-3.5 w-3.5 text-[#60a5fa]" />
                        <span className="font-mono">{step.relationship_to_prev || 'next'}</span>
                      </div>
                    )}
                    <div className="rounded-xl border border-white/[0.08] bg-[#0c0d0f] p-4">
                      <div className="flex items-center justify-between gap-3">
                        <div className="flex items-center gap-2.5">
                          <span className="flex h-5 w-5 items-center justify-center rounded-full bg-white/[0.06] font-mono text-[10px] text-zinc-300">
                            {step.step_number}
                          </span>
                          <span className="font-mono text-sm font-medium text-white">
                            {step.element_name}
                          </span>
                          <span className="rounded bg-white/[0.05] px-1.5 py-0.5 font-mono text-[10px] text-zinc-400">
                            {step.element_type}
                          </span>
                        </div>
                        <span className="font-mono text-[10px] uppercase text-zinc-500">
                          {step.resolution_status}
                        </span>
                      </div>
                      <p className="mt-2 text-xs text-zinc-400">{step.explanation}</p>
                      <div className="mt-2.5 inline-flex items-center gap-1.5 font-mono text-[11px] text-zinc-500">
                        <FileCode2 className="h-3 w-3 text-[#60a5fa]" />
                        <span>
                          {step.file_path}:{step.start_line}-{step.end_line}
                        </span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
