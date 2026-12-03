import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import {
  BookOpen,
  GitBranch,
  LayoutDashboard,
  Network,
  Plus,
  Search,
  Sparkles,
  Waypoints,
} from 'lucide-react';
import { useAtlasStore } from '../../store/useAtlasStore';

export function CommandMenu() {
  const {
    isCommandMenuOpen,
    setCommandMenuOpen,
    setConnectModalOpen,
    repositories,
    setActiveRepo,
  } = useAtlasStore();
  const [query, setQuery] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setCommandMenuOpen(!isCommandMenuOpen);
      } else if (e.key === 'Escape' && isCommandMenuOpen) {
        setCommandMenuOpen(false);
      }
    }
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isCommandMenuOpen, setCommandMenuOpen]);

  const navActions = [
    { label: 'Overview', path: '/app', icon: LayoutDashboard },
    { label: 'ATLAS Map', path: '/app/map', icon: Network },
    { label: 'ATLAS Trace', path: '/app/trace', icon: Waypoints },
    { label: 'ATLAS Intelligence', path: '/app/intelligence', icon: Sparkles },
    { label: 'ATLAS Learn', path: '/app/learn', icon: BookOpen },
  ].filter((item) => item.label.toLowerCase().includes(query.toLowerCase()));

  const filteredRepos = repositories.filter((r) =>
    r.fullName.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <AnimatePresence>
      {isCommandMenuOpen && (
        <div className="fixed inset-0 z-50 flex items-start justify-center pt-[14vh] px-4">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.15 }}
            onClick={() => setCommandMenuOpen(false)}
            className="fixed inset-0 bg-black/70 backdrop-blur-sm"
          />

          <motion.div
            initial={{ opacity: 0, y: -8, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -8, scale: 0.98 }}
            transition={{ duration: 0.16, ease: 'easeOut' }}
            role="dialog"
            aria-label="Command Menu"
            className="relative z-10 w-full max-w-lg overflow-hidden rounded-xl border border-white/[0.12] bg-[#0f1012] shadow-2xl shadow-black/90"
          >
            <div className="flex items-center gap-3 border-b border-white/[0.08] px-4 py-3.5">
              <Search className="h-4 w-4 shrink-0 text-zinc-500" />
              <input
                type="text"
                autoFocus
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Jump to module, repository, or action..."
                className="w-full bg-transparent text-sm text-white placeholder-zinc-500 focus:outline-none"
              />
              <kbd className="rounded border border-white/[0.1] bg-white/[0.04] px-1.5 py-0.5 font-mono text-[10px] text-zinc-400">
                ESC
              </kbd>
            </div>

            <div className="max-h-80 overflow-y-auto p-2 space-y-3">
              <div>
                <p className="px-2.5 pb-1.5 text-[11px] font-medium uppercase tracking-wider text-zinc-500">
                  Navigation
                </p>
                {navActions.map((item) => {
                  const Icon = item.icon;
                  return (
                    <button
                      key={item.path}
                      type="button"
                      onClick={() => {
                        navigate(item.path);
                        setCommandMenuOpen(false);
                        setQuery('');
                      }}
                      className="flex w-full items-center gap-3 rounded-lg px-2.5 py-2 text-left text-sm text-zinc-300 transition-colors hover:bg-white/[0.05] hover:text-white"
                    >
                      <Icon className="h-4 w-4 text-zinc-400" />
                      <span>{item.label}</span>
                    </button>
                  );
                })}
              </div>

              {filteredRepos.length > 0 && (
                <div>
                  <p className="px-2.5 pb-1.5 text-[11px] font-medium uppercase tracking-wider text-zinc-500">
                    Repositories
                  </p>
                  {filteredRepos.map((repo) => (
                    <button
                      key={repo.id}
                      type="button"
                      onClick={() => {
                        setActiveRepo(repo.id);
                        setCommandMenuOpen(false);
                        setQuery('');
                      }}
                      className="flex w-full items-center justify-between rounded-lg px-2.5 py-2 text-left text-sm text-zinc-300 transition-colors hover:bg-white/[0.05] hover:text-white"
                    >
                      <div className="flex items-center gap-3">
                        <GitBranch className="h-4 w-4 text-zinc-400" />
                        <span>{repo.fullName}</span>
                      </div>
                      <span className="font-mono text-xs text-zinc-500">{repo.language}</span>
                    </button>
                  ))}
                </div>
              )}

              <div className="border-t border-white/[0.08] pt-2">
                <button
                  type="button"
                  onClick={() => {
                    setCommandMenuOpen(false);
                    setConnectModalOpen(true);
                    setQuery('');
                  }}
                  className="flex w-full items-center gap-3 rounded-lg px-2.5 py-2 text-left text-sm font-medium text-[#60a5fa] transition-colors hover:bg-[#3b82f6]/10"
                >
                  <Plus className="h-4 w-4" />
                  <span>Connect new repository</span>
                </button>
              </div>
            </div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
}
