import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Layers, Maximize2, Minimize2, Network, Search, Sparkles } from 'lucide-react';
import { useAtlasStore } from '../store/useAtlasStore';
import { AtlasScene, type MapEdge, type MapNode } from '../components/map/AtlasScene';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

interface NodeDetails {
  path: string;
  language: string | null;
  line_count: number;
  symbols: { name: string; symbol_type: string; start_line: number; end_line: number }[];
  incoming: { source: string; type: string }[];
  outgoing: { target: string; type: string }[];
}

export function AtlasMapPage() {
  const { repositories, activeRepoId } = useAtlasStore();
  const activeRepo = repositories.find((r) => r.id === activeRepoId) ?? repositories[0];
  const navigate = useNavigate();

  const [nodes, setNodes] = useState<MapNode[]>([]);
  const [edges, setEdges] = useState<MapEdge[]>([]);
  const [zones, setZones] = useState<string[]>([]);
  const [zoneFilter, setZoneFilter] = useState<string>('');
  const [search, setSearch] = useState('');
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [nodeDetails, setNodeDetails] = useState<NodeDetails | null>(null);
  const [isExpanded, setIsExpanded] = useState(false);

  useEffect(() => {
    if (!activeRepo) return;
    const url = `${API_BASE}/api/repositories/${activeRepo.id}/map/graph${
      zoneFilter ? `?zone=${encodeURIComponent(zoneFilter)}` : ''
    }`;
    fetch(url)
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (data) {
          setNodes(data.nodes || []);
          setEdges(data.edges || []);
          if (!zoneFilter) setZones(data.zones || []);
        }
      })
      .catch(() => {});
  }, [activeRepo, zoneFilter]);

  useEffect(() => {
    if (!activeRepo || !selectedNodeId) {
      setNodeDetails(null);
      return;
    }
    fetch(`${API_BASE}/api/repositories/${activeRepo.id}/map/nodes/${encodeURIComponent(selectedNodeId)}/details`)
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => setNodeDetails(data))
      .catch(() => {});
  }, [activeRepo, selectedNodeId]);

  const filteredNodes = search
    ? nodes.filter((n) => n.path.toLowerCase().includes(search.toLowerCase()))
    : nodes;

  if (!activeRepo) {
    return (
      <div className="rounded-xl border border-dashed border-white/[0.12] px-6 py-16 text-center">
        <Network className="mx-auto h-5 w-5 text-zinc-500" />
        <p className="mt-3 text-sm font-medium text-zinc-200">No repository selected</p>
        <p className="mt-1 text-xs text-zinc-500">Connect a repository to explore its 3D architecture.</p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-lg font-semibold tracking-tight text-white">ATLAS Map</h1>
          <p className="font-mono text-xs text-zinc-500">
            {activeRepo.fullName} · {nodes.length} nodes · {edges.length} edges
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="absolute left-2.5 top-2 h-3.5 w-3.5 text-zinc-500" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter nodes..."
              className="rounded-lg border border-white/[0.08] bg-white/[0.02] py-1.5 pl-8 pr-3 text-xs text-white placeholder-zinc-500 focus:border-[#3b82f6] focus:outline-none"
            />
          </div>

          <div className="flex items-center gap-1 rounded-lg border border-white/[0.08] bg-white/[0.02] p-1">
            <button
              type="button"
              onClick={() => setZoneFilter('')}
              className={`rounded px-2 py-0.5 text-[11px] ${
                zoneFilter === '' ? 'bg-white/[0.1] text-white' : 'text-zinc-500 hover:text-zinc-300'
              }`}
            >
              All
            </button>
            {zones.map((z) => (
              <button
                key={z}
                type="button"
                onClick={() => setZoneFilter(z)}
                className={`rounded px-2 py-0.5 text-[11px] capitalize ${
                  zoneFilter === z ? 'bg-white/[0.1] text-white' : 'text-zinc-500 hover:text-zinc-300'
                }`}
              >
                {z}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div
          className={`relative overflow-hidden rounded-xl border border-white/[0.08] transition-all ${
            isExpanded ? 'h-[78vh] lg:col-span-12' : 'h-[64vh] lg:col-span-8'
          }`}
        >
          <button
            type="button"
            onClick={() => setIsExpanded((prev) => !prev)}
            title={isExpanded ? 'Exit expanded view' : 'Expand map'}
            className="absolute right-3 top-3 z-20 inline-flex items-center gap-1.5 rounded-lg border border-white/[0.14] bg-[#0f1012]/90 px-2.5 py-1.5 text-xs font-medium text-zinc-200 backdrop-blur-md transition-colors hover:border-white/30 hover:text-white"
          >
            {isExpanded ? (
              <>
                <Minimize2 className="h-3.5 w-3.5" />
                <span>Collapse</span>
              </>
            ) : (
              <>
                <Maximize2 className="h-3.5 w-3.5" />
                <span>Expand</span>
              </>
            )}
          </button>
          <AtlasScene
            nodes={filteredNodes}
            edges={edges}
            selectedNodeId={selectedNodeId}
            onSelectNode={setSelectedNodeId}
          />
        </div>

        {/* Contextual Inspector */}
        {!isExpanded && (
        <aside className="flex h-[64vh] flex-col justify-between overflow-y-auto rounded-xl border border-white/[0.08] bg-[#0c0d0f] p-5 lg:col-span-4">
          {!nodeDetails ? (
            <div className="flex h-full flex-col items-center justify-center text-center">
              <Layers className="h-5 w-5 text-zinc-600" />
              <p className="mt-2.5 text-xs font-medium text-zinc-300">Select a node in 3D space</p>
              <p className="mt-1 text-[11px] text-zinc-500">
                Inspect symbols, incoming/outgoing dependencies, and architectural layer.
              </p>
            </div>
          ) : (
            <div className="space-y-5">
              <div>
                <p className="font-mono text-[11px] text-[#60a5fa]">
                  {nodeDetails.language || 'File'} · {nodeDetails.line_count} lines
                </p>
                <h2 className="mt-1 break-all font-mono text-sm font-semibold text-white">
                  {nodeDetails.path}
                </h2>
              </div>

              <div className="space-y-2 border-t border-white/[0.08] pt-4">
                <p className="text-[11px] font-medium uppercase tracking-wider text-zinc-500">
                  Symbols ({nodeDetails.symbols.length})
                </p>
                <div className="max-h-36 space-y-1.5 overflow-y-auto">
                  {nodeDetails.symbols.map((s) => (
                    <div
                      key={`${s.name}-${s.start_line}`}
                      className="flex items-center justify-between font-mono text-xs text-zinc-300"
                    >
                      <span className="truncate">{s.name}</span>
                      <span className="text-[10px] text-zinc-500">L{s.start_line}</span>
                    </div>
                  ))}
                </div>
              </div>

              <div className="space-y-2 border-t border-white/[0.08] pt-4">
                <p className="text-[11px] font-medium uppercase tracking-wider text-zinc-500">
                  Dependencies ({nodeDetails.incoming.length} in · {nodeDetails.outgoing.length} out)
                </p>
                <div className="max-h-32 space-y-1 overflow-y-auto font-mono text-[11px] text-zinc-400">
                  {nodeDetails.outgoing.map((o, i) => (
                    <p key={i} className="truncate">→ {o.target}</p>
                  ))}
                  {nodeDetails.incoming.map((inc, i) => (
                    <p key={i} className="truncate text-zinc-500">← {inc.source}</p>
                  ))}
                </div>
              </div>

              <button
                type="button"
                onClick={() => navigate('/app/intelligence')}
                className="flex w-full items-center justify-center gap-2 rounded-lg border border-white/[0.12] bg-white/[0.04] px-3 py-2 text-xs font-medium text-white transition-colors hover:bg-white/[0.08]"
              >
                <Sparkles className="h-3.5 w-3.5 text-[#60a5fa]" />
                <span>Explain with ATLAS Intelligence</span>
              </button>
            </div>
          )}
        </aside>
        )}
      </div>
    </div>
  );
}
