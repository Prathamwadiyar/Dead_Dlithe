import { useEffect, useState, useCallback } from 'react';
import { Code2, Cpu, GitFork, Layers, Play, RefreshCw, Search } from 'lucide-react';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

interface AnalysisSummary {
  symbols_count: number;
  functions_count: number;
  classes_count: number;
  internal_dependencies: number;
  external_dependencies: number;
  circular_dependencies: string[][];
  status: string;
}

interface SymbolItem {
  id: string;
  name: string;
  symbol_type: string;
  qualified_name: string;
  signature: string | null;
  file_path: string;
  start_line: number;
  end_line: number;
  language: string;
}

interface ArchComponent {
  pattern_name: string;
  layer: string;
  confidence: string;
  explanation: string;
  evidence_files: string[];
}

export function CodeStructureExplorer({ repositoryId }: { repositoryId: string }) {
  const [summary, setSummary] = useState<AnalysisSummary | null>(null);
  const [symbols, setSymbols] = useState<SymbolItem[]>([]);
  const [arch, setArch] = useState<ArchComponent[]>([]);
  const [search, setSearch] = useState('');
  const [typeFilter, setTypeFilter] = useState<string>('');
  const [isAnalyzing, setIsAnalyzing] = useState(false);

  const loadAnalysisData = useCallback(async () => {
    try {
      const [sumRes, symRes, archRes] = await Promise.all([
        fetch(`${API_BASE}/api/repositories/${repositoryId}/analysis/summary`),
        fetch(
          `${API_BASE}/api/repositories/${repositoryId}/symbols?limit=40${
            typeFilter ? `&symbol_type=${encodeURIComponent(typeFilter)}` : ''
          }${search ? `&search=${encodeURIComponent(search)}` : ''}`
        ),
        fetch(`${API_BASE}/api/repositories/${repositoryId}/architecture`),
      ]);
      if (sumRes.ok) setSummary(await sumRes.json());
      if (symRes.ok) {
        const d = await symRes.json();
        setSymbols(d.symbols || []);
      }
      if (archRes.ok) {
        const a = await archRes.json();
        setArch(a.components || []);
      }
    } catch {
      // Backend offline
    }
  }, [repositoryId, search, typeFilter]);

  useEffect(() => {
    loadAnalysisData();
  }, [loadAnalysisData]);

  async function handleRunAnalysis() {
    setIsAnalyzing(true);
    try {
      const res = await fetch(`${API_BASE}/api/repositories/${repositoryId}/analyze`, {
        method: 'POST',
      });
      if (!res.ok) {
        setIsAnalyzing(false);
        return;
      }
      const interval = setInterval(async () => {
        const st = await fetch(`${API_BASE}/api/repositories/${repositoryId}/analysis/status`);
        if (!st.ok) {
          clearInterval(interval);
          setIsAnalyzing(false);
          return;
        }
        const data = await st.json();
        if (data.status === 'Completed' || data.status === 'Failed') {
          clearInterval(interval);
          setIsAnalyzing(false);
          loadAnalysisData();
        }
      }, 900);
    } catch {
      setIsAnalyzing(false);
    }
  }

  return (
    <section aria-labelledby="code-intel-heading" className="space-y-6 border-t border-white/[0.08] pt-8">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h2 id="code-intel-heading" className="text-xs font-medium uppercase tracking-wider text-zinc-500">
            Code Intelligence &amp; Structure
          </h2>
          <p className="mt-1 text-xs text-zinc-400">
            Tree-sitter AST symbols, resolved dependencies, and architectural layers.
          </p>
        </div>

        <button
          type="button"
          onClick={handleRunAnalysis}
          disabled={isAnalyzing}
          className="inline-flex items-center gap-2 rounded-lg border border-white/[0.14] bg-white/[0.04] px-3.5 py-2 text-xs font-medium text-white transition-colors hover:border-white/[0.28] hover:bg-white/[0.08] disabled:opacity-50"
        >
          {isAnalyzing ? (
            <>
              <RefreshCw className="h-3.5 w-3.5 animate-spin text-[#60a5fa]" />
              <span>Analyzing AST...</span>
            </>
          ) : (
            <>
              <Play className="h-3.5 w-3.5 text-[#3b82f6]" />
              <span>{summary?.status === 'Completed' ? 'Re-run Analysis' : 'Run Code Analysis'}</span>
            </>
          )}
        </button>
      </div>

      {/* Metrics Strip */}
      {summary && summary.status !== 'NotStarted' && (
        <div className="grid grid-cols-2 divide-x divide-y divide-white/[0.08] border border-white/[0.08] sm:grid-cols-5 sm:divide-y-0">
          <div className="p-4">
            <p className="font-mono text-[11px] text-zinc-500">Functions</p>
            <p className="mt-1 text-lg font-semibold text-white">{summary.functions_count}</p>
          </div>
          <div className="p-4">
            <p className="font-mono text-[11px] text-zinc-500">Classes / Types</p>
            <p className="mt-1 text-lg font-semibold text-white">{summary.classes_count}</p>
          </div>
          <div className="p-4">
            <p className="font-mono text-[11px] text-zinc-500">Internal Deps</p>
            <p className="mt-1 text-lg font-semibold text-white">{summary.internal_dependencies}</p>
          </div>
          <div className="p-4">
            <p className="font-mono text-[11px] text-zinc-500">External Deps</p>
            <p className="mt-1 text-lg font-semibold text-white">{summary.external_dependencies}</p>
          </div>
          <div className="col-span-2 p-4 sm:col-span-1">
            <p className="font-mono text-[11px] text-zinc-500">Circular Deps</p>
            <p className="mt-1 text-lg font-semibold text-white">
              {summary.circular_dependencies?.length || 0}
            </p>
          </div>
        </div>
      )}

      {/* Architecture Patterns */}
      {arch.length > 0 && (
        <div className="space-y-2.5">
          <p className="flex items-center gap-2 text-xs font-medium text-zinc-400">
            <Layers className="h-3.5 w-3.5 text-[#60a5fa]" />
            <span>Detected Architecture</span>
          </p>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {arch.map((c) => (
              <div
                key={`${c.layer}-${c.pattern_name}`}
                className="rounded-lg border border-white/[0.08] bg-white/[0.015] p-4"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-white">{c.pattern_name}</span>
                  <span className="font-mono text-[10px] uppercase text-zinc-500">
                    {c.layer} · {c.confidence}
                  </span>
                </div>
                <p className="mt-1.5 text-xs text-zinc-400">{c.explanation}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Symbol Explorer */}
      <div className="space-y-3">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative flex-1 max-w-sm">
            <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-zinc-500" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter symbols by name..."
              className="w-full rounded-lg border border-white/[0.08] bg-white/[0.02] py-1.5 pl-8 pr-3 text-xs text-white placeholder-zinc-500 focus:border-[#3b82f6] focus:outline-none"
            />
          </div>

          <div className="flex items-center gap-1.5">
            {['', 'function', 'method', 'class', 'interface'].map((t) => (
              <button
                key={t || 'all'}
                type="button"
                onClick={() => setTypeFilter(t)}
                className={`rounded-md px-2.5 py-1 text-[11px] font-medium transition-colors ${
                  typeFilter === t
                    ? 'bg-white/[0.1] text-white'
                    : 'text-zinc-500 hover:text-zinc-300'
                }`}
              >
                {t ? t : 'All'}
              </button>
            ))}
          </div>
        </div>

        {symbols.length === 0 ? (
          <div className="rounded-lg border border-white/[0.08] px-4 py-8 text-center text-xs text-zinc-500">
            No symbols extracted yet. Click <span className="text-zinc-300">Run Code Analysis</span> to parse this repository.
          </div>
        ) : (
          <div className="divide-y divide-white/[0.06] border-y border-white/[0.08]">
            {symbols.map((sym) => (
              <div
                key={sym.id}
                className="flex items-center justify-between gap-4 px-2 py-2.5 text-xs hover:bg-white/[0.02]"
              >
                <div className="flex min-w-0 items-center gap-3">
                  {sym.symbol_type === 'class' || sym.symbol_type === 'interface' ? (
                    <Cpu className="h-3.5 w-3.5 shrink-0 text-[#60a5fa]" />
                  ) : sym.symbol_type === 'method' ? (
                    <GitFork className="h-3.5 w-3.5 shrink-0 text-zinc-400" />
                  ) : (
                    <Code2 className="h-3.5 w-3.5 shrink-0 text-zinc-400" />
                  )}
                  <div className="min-w-0">
                    <p className="truncate font-mono font-medium text-zinc-100">
                      {sym.signature || sym.name}
                    </p>
                    <p className="truncate font-mono text-[11px] text-zinc-500">
                      {sym.file_path}:{sym.start_line}-{sym.end_line}
                    </p>
                  </div>
                </div>
                <span className="shrink-0 rounded bg-white/[0.04] px-2 py-0.5 font-mono text-[10px] text-zinc-400">
                  {sym.symbol_type}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
