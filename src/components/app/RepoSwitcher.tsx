import { useState, useRef, useEffect } from 'react';
import { Check, ChevronsUpDown, FolderArchive, GitBranch, Lock, Plus, Search } from 'lucide-react';
import { AnimatePresence, motion } from 'framer-motion';
import { useAtlasStore } from '../../store/useAtlasStore';

export function RepoSwitcher() {
  const {
    repositories,
    activeRepoId,
    setActiveRepo,
    setConnectModalOpen,
    githubUser,
    githubRepos,
    connectGithubRepository,
  } = useAtlasStore();
  const [open, setOpen] = useState(false);
  const [ghSearch, setGhSearch] = useState('');
  const containerRef = useRef<HTMLDivElement>(null);

  const activeRepo = repositories.find((r) => r.id === activeRepoId) ?? repositories[0];

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const filteredGhRepos = githubRepos.filter((r) =>
    r.full_name.toLowerCase().includes(ghSearch.toLowerCase())
  );

  return (
    <div ref={containerRef} className="relative">
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        aria-expanded={open}
        aria-label="Switch repository"
        className="flex w-full items-center justify-between gap-2.5 rounded-lg border border-white/[0.08] bg-white/[0.02] px-3 py-2 text-left transition-colors hover:border-white/[0.15] hover:bg-white/[0.04] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#3b82f6]/60"
      >
        <div className="flex min-w-0 items-center gap-2.5">
          <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-white/[0.06] text-white/80">
            {activeRepo?.source === 'zip' ? (
              <FolderArchive className="h-3.5 w-3.5" />
            ) : (
              <GitBranch className="h-3.5 w-3.5" />
            )}
          </span>
          <div className="min-w-0">
            <p className="truncate text-xs font-medium text-white">
              {activeRepo ? activeRepo.fullName : 'No repository'}
            </p>
            <p className="truncate font-mono text-[11px] text-zinc-500">
              {activeRepo ? `${activeRepo.language} · ${activeRepo.branch}` : 'Connect a codebase'}
            </p>
          </div>
        </div>
        <ChevronsUpDown className="h-3.5 w-3.5 shrink-0 text-zinc-500" />
      </button>

      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, y: -4, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -4, scale: 0.98 }}
            transition={{ duration: 0.14, ease: 'easeOut' }}
            className="absolute left-0 right-0 z-50 mt-1.5 overflow-hidden rounded-lg border border-white/[0.1] bg-[#0f1012] shadow-2xl shadow-black/80"
          >
            <div className="max-h-72 overflow-y-auto p-1">
              {repositories.length > 0 && (
                <div className="mb-1">
                  <p className="px-2.5 py-1 text-[10px] font-medium uppercase tracking-wider text-zinc-500">
                    Connected
                  </p>
                  {repositories.map((repo) => {
                    const isSelected = repo.id === activeRepo?.id;
                    return (
                      <button
                        key={repo.id}
                        type="button"
                        onClick={() => {
                          setActiveRepo(repo.id);
                          setOpen(false);
                        }}
                        className="flex w-full items-center justify-between gap-2 rounded-md px-2.5 py-2 text-left text-xs transition-colors hover:bg-white/[0.05]"
                      >
                        <div className="min-w-0">
                          <p className="truncate font-medium text-zinc-100">{repo.fullName}</p>
                          <p className="truncate font-mono text-[10px] text-zinc-500">
                            {repo.filesCount.toLocaleString()} files · {repo.language}
                          </p>
                        </div>
                        {isSelected && <Check className="h-3.5 w-3.5 shrink-0 text-[#3b82f6]" />}
                      </button>
                    );
                  })}
                </div>
              )}

              {githubUser && (
                <div className="border-t border-white/[0.08] pt-1.5">
                  <p className="px-2.5 py-1 text-[10px] font-medium uppercase tracking-wider text-zinc-500">
                    GitHub ({githubUser.login})
                  </p>
                  <div className="relative px-2 pb-1.5">
                    <Search className="absolute left-4 top-2 h-3 w-3 text-zinc-500" />
                    <input
                      type="text"
                      value={ghSearch}
                      onChange={(e) => setGhSearch(e.target.value)}
                      placeholder="Filter GitHub repos..."
                      className="w-full rounded border border-white/[0.08] bg-black/40 py-1 pl-6 pr-2 text-[11px] text-white placeholder-zinc-600 focus:border-[#3b82f6] focus:outline-none"
                    />
                  </div>
                  {filteredGhRepos.slice(0, 20).map((gh) => (
                    <button
                      key={gh.id}
                      type="button"
                      onClick={() => {
                        setOpen(false);
                        connectGithubRepository(gh.html_url, gh.default_branch).catch(() => {});
                      }}
                      className="flex w-full items-center justify-between gap-2 rounded-md px-2.5 py-1.5 text-left text-xs transition-colors hover:bg-white/[0.05]"
                    >
                      <div className="min-w-0">
                        <p className="truncate font-medium text-zinc-200">{gh.full_name}</p>
                        <p className="truncate font-mono text-[10px] text-zinc-500">
                          {gh.language} · {gh.default_branch}
                        </p>
                      </div>
                      {gh.private && <Lock className="h-3 w-3 shrink-0 text-zinc-500" />}
                    </button>
                  ))}
                </div>
              )}

              {repositories.length === 0 && !githubUser && (
                <div className="px-3 py-4 text-center text-xs text-zinc-500">
                  No repositories connected
                </div>
              )}
            </div>

            <div className="border-t border-white/[0.08] p-1">
              <button
                type="button"
                onClick={() => {
                  setOpen(false);
                  setConnectModalOpen(true);
                }}
                className="flex w-full items-center gap-2 rounded-md px-2.5 py-2 text-xs font-medium text-zinc-300 transition-colors hover:bg-white/[0.05] hover:text-white"
              >
                <Plus className="h-3.5 w-3.5 text-[#3b82f6]" />
                <span>Connect repository</span>
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
