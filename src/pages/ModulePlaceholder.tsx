import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { ArrowLeft, BookOpen, Network, Sparkles, Waypoints } from 'lucide-react';
import { useAtlasStore } from '../store/useAtlasStore';
import type { AtlasModuleId } from '../types/atlas';

interface ModulePlaceholderProps {
  moduleId: AtlasModuleId;
}

const MODULE_META: Record<
  AtlasModuleId,
  {
    title: string;
    subtitle: string;
    phase: string;
    capabilities: string[];
    icon: typeof Network;
  }
> = {
  map: {
    title: 'ATLAS Map',
    subtitle: 'Interactive 3D visualization of files, modules, functions, and dependencies.',
    phase: 'Phase 6',
    capabilities: [
      'Three.js + React Three Fiber spatial graph',
      'Module & symbol dependency clustering',
      'Interactive node inspection & filtering',
    ],
    icon: Network,
  },
  trace: {
    title: 'ATLAS Trace',
    subtitle: 'Trace how features execute across files, functions, APIs, and databases.',
    phase: 'Phase 6',
    capabilities: [
      'End-to-end call graph & request flow',
      'Step-by-step execution breakdown',
      'Cross-file symbol resolution',
    ],
    icon: Waypoints,
  },
  intelligence: {
    title: 'ATLAS Intelligence',
    subtitle: 'Natural-language codebase investigation powered by Hybrid RAG.',
    phase: 'Phase 5',
    capabilities: [
      'Multi-file architectural reasoning',
      'FAISS vector + SQLite FTS5 keyword retrieval',
      'Grounded answers with exact source references',
    ],
    icon: Sparkles,
  },
  learn: {
    title: 'ATLAS Learn',
    subtitle: 'Line-by-line explanations, guided walkthroughs, and interactive code quizzes.',
    phase: 'Phase 7',
    capabilities: [
      'Repository-specific learning paths',
      'Line-by-line Monaco Editor annotations',
      'Auto-generated comprehension quizzes',
    ],
    icon: BookOpen,
  },
};

export function ModulePlaceholder({ moduleId }: ModulePlaceholderProps) {
  const { repositories, activeRepoId } = useAtlasStore();
  const activeRepo = repositories.find((r) => r.id === activeRepoId) ?? repositories[0];
  const meta = MODULE_META[moduleId];
  const Icon = meta.icon;

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.22, ease: 'easeOut' }}
      className="space-y-8"
    >
      <div className="flex items-center justify-between border-b border-white/[0.08] pb-6">
        <div className="space-y-1.5">
          <div className="flex items-center gap-2.5">
            <Icon className="h-4 w-4 text-[#60a5fa]" />
            <span className="font-mono text-xs uppercase tracking-wider text-zinc-500">
              {meta.phase} Module
            </span>
          </div>
          <h1 className="text-2xl font-semibold tracking-tight text-white sm:text-3xl">
            {meta.title}
          </h1>
          <p className="max-w-xl text-sm text-zinc-400">{meta.subtitle}</p>
        </div>

        <Link
          to="/app"
          className="inline-flex items-center gap-1.5 rounded-lg border border-white/[0.1] px-3 py-1.5 text-xs font-medium text-zinc-300 transition-colors hover:border-white/[0.2] hover:text-white"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          <span>Overview</span>
        </Link>
      </div>

      <div className="rounded-xl border border-white/[0.08] bg-white/[0.015] p-6 sm:p-8">
        <div className="flex flex-col justify-between gap-6 sm:flex-row sm:items-center">
          <div>
            <p className="font-mono text-xs text-zinc-500">Active Target</p>
            <p className="mt-1 text-base font-medium text-white">
              {activeRepo ? activeRepo.fullName : 'No repository selected'}
            </p>
          </div>
          <span className="inline-flex w-fit items-center rounded-full border border-[#3b82f6]/30 bg-[#3b82f6]/10 px-3 py-1 font-mono text-xs text-[#60a5fa]">
            Scheduled for {meta.phase}
          </span>
        </div>

        <div className="mt-8 border-t border-white/[0.08] pt-6">
          <p className="text-xs font-medium uppercase tracking-wider text-zinc-500">
            Planned Capabilities
          </p>
          <ul className="mt-4 space-y-2.5">
            {meta.capabilities.map((cap) => (
              <li key={cap} className="flex items-center gap-3 text-sm text-zinc-300">
                <span className="h-1 w-1 rounded-full bg-[#3b82f6]" />
                <span>{cap}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </motion.div>
  );
}
