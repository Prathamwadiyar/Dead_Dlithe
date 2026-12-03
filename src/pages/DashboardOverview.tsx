import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  ArrowUpRight,
  BookOpen,
  FolderArchive,
  GitBranch,
  Network,
  Plus,
  Sparkles,
  Trash2,
  Waypoints,
} from 'lucide-react';
import { useAtlasStore } from '../store/useAtlasStore';
import { CodeStructureExplorer } from '../components/app/CodeStructureExplorer';

const MODULES = [
  {
    id: 'map',
    title: 'ATLAS Map',
    description: 'Interactive 3D architecture & dependency topology.',
    to: '/app/map',
    icon: Network,
  },
  {
    id: 'trace',
    title: 'ATLAS Trace',
    description: 'Step-by-step execution paths across APIs & data.',
    to: '/app/trace',
    icon: Waypoints,
  },
  {
    id: 'intelligence',
    title: 'ATLAS Intelligence',
    description: 'Multi-file natural language investigation & RAG.',
    to: '/app/intelligence',
    icon: Sparkles,
  },
  {
    id: 'learn',
    title: 'ATLAS Learn',
    description: 'Guided walkthroughs, explanations & code quizzes.',
    to: '/app/learn',
    icon: BookOpen,
  },
] as const;

export function DashboardOverview() {
  const {
    repositories,
    activeRepoId,
    activities,
    setActiveRepo,
    setConnectModalOpen,
    removeRepository,
  } = useAtlasStore();

  const activeRepo = repositories.find((r) => r.id === activeRepoId) ?? repositories[0];

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, ease: 'easeOut' }}
      className="space-y-12"
    >
      {/* Editorial Welcome Header */}
      <section className="flex flex-col justify-between gap-6 border-b border-white/[0.08] pb-8 md:flex-row md:items-end">
        <div className="max-w-2xl space-y-2">
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-zinc-500">
            Codebase Intelligence
          </p>
          <h1 className="text-3xl font-semibold tracking-[-0.03em] text-white sm:text-4xl">
            {activeRepo ? activeRepo.fullName : 'Welcome to ATLAS'}
          </h1>
          <p className="text-sm leading-relaxed text-zinc-400">
            {activeRepo
              ? `${activeRepo.filesCount.toLocaleString()} files and ${activeRepo.functionsCount.toLocaleString()} functions indexed on ${activeRepo.branch}. Select a module below to explore.`
              : 'Connect a GitHub repository or upload a ZIP archive to begin architectural analysis.'}
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => setConnectModalOpen(true)}
            className="inline-flex items-center gap-2 rounded-lg border border-white/[0.14] bg-white/[0.04] px-4 py-2 text-xs font-medium text-white transition-colors hover:border-white/[0.28] hover:bg-white/[0.08]"
          >
            <Plus className="h-3.5 w-3.5 text-[#3b82f6]" />
            <span>Connect Repository</span>
          </button>
        </div>
      </section>

      {/* Quick Access to ATLAS Modules */}
      <section aria-labelledby="modules-heading" className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 id="modules-heading" className="text-xs font-medium uppercase tracking-wider text-zinc-500">
            Core Modules
          </h2>
        </div>

        <div className="grid grid-cols-1 divide-y divide-white/[0.08] border-y border-white/[0.08] sm:grid-cols-2 sm:divide-y-0 lg:grid-cols-4 lg:divide-x">
          {MODULES.map((mod) => {
            const Icon = mod.icon;
            return (
              <Link
                key={mod.id}
                to={mod.to}
                className="group flex flex-col justify-between gap-6 p-5 transition-colors hover:bg-white/[0.025]"
              >
                <div className="flex items-center justify-between">
                  <Icon className="h-4 w-4 text-zinc-400 transition-colors group-hover:text-[#60a5fa]" />
                  <ArrowUpRight className="h-3.5 w-3.5 text-zinc-600 transition-transform duration-200 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-zinc-300" />
                </div>
                <div>
                  <h3 className="text-sm font-medium text-white">{mod.title}</h3>
                  <p className="mt-1 text-xs leading-relaxed text-zinc-500">{mod.description}</p>
                </div>
              </Link>
            );
          })}
        </div>
      </section>

      {activeRepo && <CodeStructureExplorer repositoryId={activeRepo.id} />}

      {/* Asymmetric Split: Repositories + Activity */}
      <section className="grid grid-cols-1 gap-10 lg:grid-cols-12">
        {/* Recently Analyzed Repositories */}
        <div className="space-y-4 lg:col-span-7">
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-medium uppercase tracking-wider text-zinc-500">
              Connected Repositories
            </h2>
            <span className="font-mono text-xs text-zinc-500">
              {repositories.length} total
            </span>
          </div>

          {repositories.length === 0 ? (
            <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-white/[0.12] px-6 py-14 text-center">
              <GitBranch className="h-5 w-5 text-zinc-500" />
              <p className="mt-3 text-sm font-medium text-zinc-200">No repositories connected</p>
              <p className="mt-1 max-w-xs text-xs text-zinc-500">
                Connect a GitHub repository or upload a ZIP archive to start mapping your codebase.
              </p>
              <button
                type="button"
                onClick={() => setConnectModalOpen(true)}
                className="mt-5 inline-flex items-center gap-1.5 rounded-lg bg-white px-4 py-2 text-xs font-semibold text-black transition-opacity hover:opacity-90"
              >
                <Plus className="h-3.5 w-3.5" />
                <span>Connect Repository</span>
              </button>
            </div>
          ) : (
            <div className="divide-y divide-white/[0.08] border-y border-white/[0.08]">
              {repositories.map((repo) => {
                const isActive = repo.id === activeRepo?.id;
                return (
                  <div
                    key={repo.id}
                    onClick={() => setActiveRepo(repo.id)}
                    role="button"
                    tabIndex={0}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        setActiveRepo(repo.id);
                      }
                    }}
                    className={`group flex cursor-pointer items-center justify-between gap-4 px-3 py-4 transition-colors ${
                      isActive ? 'bg-white/[0.03]' : 'hover:bg-white/[0.02]'
                    }`}
                  >
                    <div className="flex min-w-0 items-center gap-3.5">
                      <span
                        className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border ${
                          isActive
                            ? 'border-[#3b82f6]/40 bg-[#3b82f6]/10 text-[#60a5fa]'
                            : 'border-white/[0.08] bg-white/[0.02] text-zinc-400'
                        }`}
                      >
                        {repo.source === 'zip' ? (
                          <FolderArchive className="h-4 w-4" />
                        ) : (
                          <GitBranch className="h-4 w-4" />
                        )}
                      </span>

                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <p className="truncate text-sm font-medium text-white">{repo.fullName}</p>
                          {repo.status === 'indexing' ? (
                            <span className="inline-flex items-center gap-1.5 rounded-full bg-[#3b82f6]/15 px-2 py-0.5 font-mono text-[10px] text-[#60a5fa]">
                              <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-[#3b82f6]" />
                              Indexing {repo.progress}%
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1 rounded-full bg-white/[0.05] px-2 py-0.5 font-mono text-[10px] text-zinc-400">
                              Ready
                            </span>
                          )}
                        </div>
                        <p className="mt-0.5 font-mono text-xs text-zinc-500">
                          {repo.language} · {repo.filesCount.toLocaleString()} files · {repo.lastAnalyzedAt}
                        </p>
                      </div>
                    </div>

                    <button
                      type="button"
                      aria-label={`Remove ${repo.fullName}`}
                      onClick={(e) => {
                        e.stopPropagation();
                        removeRepository(repo.id);
                      }}
                      className="rounded-md p-1.5 text-zinc-600 opacity-0 transition-all hover:bg-white/[0.06] hover:text-zinc-300 group-hover:opacity-100 focus:opacity-100"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Repository Activity */}
        <div className="space-y-4 lg:col-span-5">
          <h2 className="text-xs font-medium uppercase tracking-wider text-zinc-500">
            Recent Activity
          </h2>

          <div className="space-y-4 border-l border-white/[0.08] pl-5">
            {activities.slice(0, 5).map((item) => (
              <div key={item.id} className="relative space-y-1">
                <span className="absolute -left-[25px] top-1.5 h-2 w-2 rounded-full border border-white/20 bg-[#08090a]" />
                <div className="flex items-baseline justify-between gap-2">
                  <p className="text-xs font-medium text-zinc-200">{item.action}</p>
                  <span className="shrink-0 font-mono text-[10px] text-zinc-500">
                    {item.timestamp}
                  </span>
                </div>
                <p className="text-xs text-zinc-500">{item.detail}</p>
                <p className="font-mono text-[11px] text-zinc-600">{item.repoName}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </motion.div>
  );
}
