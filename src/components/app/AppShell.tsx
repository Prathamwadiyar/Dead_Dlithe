import { useEffect } from 'react';
import { NavLink, Outlet, Link } from 'react-router-dom';
import {
  BookOpen,
  Command,
  GitBranch,
  LayoutDashboard,
  LogOut,
  Menu,
  Network,
  Plus,
  Settings,
  Sparkles,
  Waypoints,
  X,
} from 'lucide-react';
import { useAtlasStore } from '../../store/useAtlasStore';
import { RepoSwitcher } from './RepoSwitcher';
import { CommandMenu } from './CommandMenu';
import { ConnectRepoModal } from './ConnectRepoModal';

const NAV_LINKS = [
  { to: '/app', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/app/map', label: 'ATLAS Map', icon: Network, end: false },
  { to: '/app/trace', label: 'ATLAS Trace', icon: Waypoints, end: false },
  { to: '/app/intelligence', label: 'ATLAS Intelligence', icon: Sparkles, end: false },
  { to: '/app/learn', label: 'ATLAS Learn', icon: BookOpen, end: false },
] as const;

export function AppShell() {
  const {
    setCommandMenuOpen,
    setConnectModalOpen,
    isSidebarOpen,
    setSidebarOpen,
    githubUser,
    fetchRepositories,
    fetchGithubSession,
    loginWithFirebaseGithub,
    logoutGithub,
  } = useAtlasStore();

  useEffect(() => {
    fetchRepositories();
    fetchGithubSession();
  }, [fetchRepositories, fetchGithubSession]);

  const sidebarContent = (
    <div className="flex h-full flex-col justify-between bg-[#08090a] px-3.5 py-5">
      <div className="space-y-6">
        <div className="flex items-center justify-between px-2">
          <Link
            to="/"
            className="text-sm font-bold tracking-[0.26em] text-white uppercase transition-opacity hover:opacity-80"
          >
            ATLAS
          </Link>
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close navigation"
            className="rounded-md p-1 text-zinc-400 hover:text-white lg:hidden"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <RepoSwitcher />

        <nav aria-label="Application Navigation" className="space-y-1">
          <p className="px-2.5 pb-1.5 text-[11px] font-medium uppercase tracking-wider text-zinc-500">
            Workspace
          </p>
          {NAV_LINKS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-2.5 py-2 text-[13px] font-medium transition-colors ${
                    isActive
                      ? 'bg-white/[0.08] text-white'
                      : 'text-zinc-400 hover:bg-white/[0.04] hover:text-zinc-200'
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>
      </div>

      <div className="space-y-1 border-t border-white/[0.08] pt-4">
        <button
          type="button"
          onClick={() => setCommandMenuOpen(true)}
          className="flex w-full items-center justify-between rounded-lg px-2.5 py-2 text-[13px] text-zinc-400 transition-colors hover:bg-white/[0.04] hover:text-zinc-200"
        >
          <span className="flex items-center gap-3">
            <Command className="h-4 w-4" />
            <span>Command Menu</span>
          </span>
          <kbd className="rounded border border-white/[0.1] bg-white/[0.03] px-1.5 py-0.5 font-mono text-[10px] text-zinc-500">
            ⌘K
          </kbd>
        </button>

        <div className="flex items-center justify-between rounded-lg px-2.5 py-2">
          <div className="flex items-center gap-2.5">
            <div className="flex h-6 w-6 items-center justify-center rounded-full bg-[#3b82f6]/20 text-[11px] font-semibold text-[#60a5fa]">
              D
            </div>
            <div className="leading-tight">
              <p className="text-xs font-medium text-zinc-200">Developer</p>
              <p className="text-[10px] text-zinc-500">Workspace</p>
            </div>
          </div>
          <button
            type="button"
            aria-label="Settings"
            className="rounded-md p-1 text-zinc-500 transition-colors hover:bg-white/[0.05] hover:text-zinc-200"
          >
            <Settings className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen w-full bg-[#08090a] text-[#f4f4f5]">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 border-r border-white/[0.08] lg:block">
        <div className="sticky top-0 h-screen">{sidebarContent}</div>
      </aside>

      {/* Mobile / Tablet Drawer */}
      {isSidebarOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            onClick={() => setSidebarOpen(false)}
            className="fixed inset-0 bg-black/70 backdrop-blur-sm"
          />
          <aside className="relative z-10 w-64 border-r border-white/[0.08] bg-[#08090a]">
            {sidebarContent}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-white/[0.08] bg-[#08090a]/85 px-4 backdrop-blur-md sm:px-8">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation"
              className="rounded-md p-1.5 text-zinc-400 hover:bg-white/[0.05] hover:text-white lg:hidden"
            >
              <Menu className="h-4 w-4" />
            </button>
            <span className="font-mono text-xs text-zinc-500">
              atlas / workspace
            </span>
          </div>

          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={() => setCommandMenuOpen(true)}
              className="hidden items-center gap-2 rounded-lg border border-white/[0.08] bg-white/[0.02] px-3 py-1.5 text-xs text-zinc-400 transition-colors hover:border-white/[0.15] hover:text-zinc-200 sm:flex"
            >
              <span>Search...</span>
              <kbd className="font-mono text-[10px] text-zinc-500">⌘K</kbd>
            </button>

            <button
              type="button"
              onClick={() => setConnectModalOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-white px-3 py-1.5 text-xs font-semibold text-black transition-opacity hover:opacity-90"
            >
              <Plus className="h-3.5 w-3.5" />
              <span>Connect</span>
            </button>

            {githubUser ? (
              <div className="flex items-center gap-2 rounded-lg border border-white/[0.08] bg-white/[0.02] px-2.5 py-1">
                <img
                  src={githubUser.avatar_url}
                  alt={githubUser.login}
                  className="h-5 w-5 rounded-full"
                />
                <span className="hidden font-mono text-xs text-zinc-200 sm:inline">
                  {githubUser.login}
                </span>
                <button
                  type="button"
                  onClick={logoutGithub}
                  title="Sign out of GitHub"
                  className="rounded p-0.5 text-zinc-500 hover:text-white"
                >
                  <LogOut className="h-3.5 w-3.5" />
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={() => loginWithFirebaseGithub().catch(() => {})}
                className="inline-flex items-center gap-1.5 rounded-lg border border-white/[0.12] bg-white/[0.04] px-3 py-1.5 text-xs font-medium text-white transition-colors hover:bg-white/[0.08]"
              >
                <GitBranch className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">Sign in with GitHub</span>
              </button>
            )}
          </div>
        </header>

        <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-8 sm:py-10">
          <Outlet />
        </main>
      </div>

      <CommandMenu />
      <ConnectRepoModal />
    </div>
  );
}
