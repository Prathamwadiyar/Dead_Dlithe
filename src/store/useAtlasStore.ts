import { create } from 'zustand';
import { GithubAuthProvider, signInWithPopup, signOut } from 'firebase/auth';
import { auth, githubProvider, isFirebaseConfigured } from '../lib/firebase';
import type { ActivityItem, Repository } from '../types/atlas';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

interface BackendRepo {
  id: string;
  name: string;
  owner: string;
  full_name: string;
  source_type: 'github' | 'zip';
  url?: string;
  selected_branch: string;
  languages: Record<string, number>;
  frameworks: string[];
  total_files: number;
  source_files_count: number;
  status: 'ready' | 'indexing' | 'queued' | 'error';
  job?: {
    status: string;
    progress: number;
    current_step: string;
    error_message?: string | null;
  } | null;
}

function mapBackendRepo(r: BackendRepo): Repository {
  const topLang =
    Object.entries(r.languages || {}).sort((a, b) => b[1] - a[1])[0]?.[0] || 'Mixed';
  return {
    id: r.id,
    name: r.name,
    owner: r.owner,
    fullName: r.full_name,
    source: r.source_type,
    url: r.url,
    branch: r.selected_branch,
    language: topLang,
    filesCount: r.total_files,
    functionsCount: r.source_files_count,
    lastAnalyzedAt: r.status === 'ready' ? 'Indexed' : r.job?.current_step || 'Processing',
    status: r.status === 'ready' ? 'ready' : r.status === 'error' ? 'error' : 'indexing',
    progress: r.job?.progress ?? (r.status === 'ready' ? 100 : 15),
  };
}

export interface GithubUser {
  login: string;
  name: string | null;
  avatar_url: string;
}

export interface GithubRepoItem {
  id: number;
  name: string;
  full_name: string;
  html_url: string;
  default_branch: string;
  language: string;
  private: boolean;
}

interface AtlasState {
  repositories: Repository[];
  activeRepoId: string | null;
  activities: ActivityItem[];
  githubUser: GithubUser | null;
  githubRepos: GithubRepoItem[];
  isCommandMenuOpen: boolean;
  isConnectModalOpen: boolean;
  isSidebarOpen: boolean;

  setActiveRepo: (id: string) => void;
  setCommandMenuOpen: (open: boolean) => void;
  setConnectModalOpen: (open: boolean) => void;
  setSidebarOpen: (open: boolean) => void;
  fetchRepositories: () => Promise<void>;
  fetchGithubSession: () => Promise<void>;
  fetchGithubRepos: () => Promise<void>;
  loginWithFirebaseGithub: () => Promise<void>;
  logoutGithub: () => Promise<void>;
  connectGithubRepository: (url: string, branch?: string, token?: string) => Promise<void>;
  uploadZipRepository: (file: File) => Promise<void>;
  pollRepositoryStatus: (repoId: string) => void;
  removeRepository: (id: string) => Promise<void>;
}

export const useAtlasStore = create<AtlasState>((set, get) => ({
  repositories: [],
  activeRepoId: null,
  activities: [],
  githubUser: null,
  githubRepos: [],
  isCommandMenuOpen: false,
  isConnectModalOpen: false,
  isSidebarOpen: false,

  setActiveRepo: (id) => set({ activeRepoId: id }),
  setCommandMenuOpen: (open) => set({ isCommandMenuOpen: open }),
  setConnectModalOpen: (open) => set({ isConnectModalOpen: open }),
  setSidebarOpen: (open) => set({ isSidebarOpen: open }),

  fetchRepositories: async () => {
    try {
      const res = await fetch(`${API_BASE}/api/repositories`);
      if (!res.ok) return;
      const data = await res.json();
      const mapped: Repository[] = (data.repositories || []).map(mapBackendRepo);
      set((state) => ({
        repositories: mapped,
        activeRepoId: state.activeRepoId ?? mapped[0]?.id ?? null,
      }));
    } catch {
      // Backend offline; keep current state
    }
  },

  fetchGithubSession: async () => {
    try {
      const res = await fetch(`${API_BASE}/api/auth/github/me`, { credentials: 'include' });
      if (!res.ok) return;
      const data = await res.json();
      if (data.authenticated && data.user) {
        set({ githubUser: data.user });
        await get().fetchGithubRepos();
      } else {
        set({ githubUser: null, githubRepos: [] });
      }
    } catch {
      // Backend offline
    }
  },

  fetchGithubRepos: async () => {
    try {
      const res = await fetch(`${API_BASE}/api/auth/github/repos`, { credentials: 'include' });
      if (!res.ok) return;
      const data = await res.json();
      set({ githubRepos: data.repositories || [] });
    } catch {
      // Ignore
    }
  },

  loginWithFirebaseGithub: async () => {
    if (!isFirebaseConfigured) {
      window.location.href = `${API_BASE}/api/auth/github/login`;
      return;
    }
    const result = await signInWithPopup(auth, githubProvider);
    const credential = GithubAuthProvider.credentialFromResult(result);
    const accessToken = credential?.accessToken;
    if (!accessToken) {
      throw new Error('GitHub access token not returned by Firebase.');
    }
    await fetch(`${API_BASE}/api/auth/github/session`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ access_token: accessToken }),
    });
    await get().fetchGithubSession();
  },

  logoutGithub: async () => {
    if (isFirebaseConfigured) {
      await signOut(auth).catch(() => {});
    }
    await fetch(`${API_BASE}/api/auth/github/logout`, {
      method: 'POST',
      credentials: 'include',
    }).catch(() => {});
    set({ githubUser: null, githubRepos: [] });
  },

  connectGithubRepository: async (url, branch, token) => {
    const res = await fetch(`${API_BASE}/api/repositories/github`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        url,
        branch: branch?.trim() || null,
        token: token?.trim() || null,
      }),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: 'Failed to connect repository.' }));
      throw new Error(err.detail || 'Failed to connect repository.');
    }

    const data = await res.json();
    await get().fetchRepositories();
    set({ activeRepoId: data.repository_id });
    get().pollRepositoryStatus(data.repository_id);
  },

  uploadZipRepository: async (file) => {
    const formData = new FormData();
    formData.append('file', file);

    const res = await fetch(`${API_BASE}/api/uploads/zip`, {
      method: 'POST',
      body: formData,
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: 'Failed to upload ZIP archive.' }));
      throw new Error(err.detail || 'Failed to upload ZIP archive.');
    }

    const data = await res.json();
    await get().fetchRepositories();
    set({ activeRepoId: data.repository_id });
    get().pollRepositoryStatus(data.repository_id);
  },

  pollRepositoryStatus: (repoId) => {
    const interval = setInterval(async () => {
      try {
        const res = await fetch(`${API_BASE}/api/repositories/${repoId}/status`);
        if (!res.ok) {
          clearInterval(interval);
          return;
        }
        const data = await res.json();
        await get().fetchRepositories();

        if (
          data.repository_status === 'ready' ||
          data.repository_status === 'failed' ||
          data.job?.status === 'Completed' ||
          data.job?.status === 'Failed'
        ) {
          clearInterval(interval);
        }
      } catch {
        clearInterval(interval);
      }
    }, 1000);
  },

  removeRepository: async (id) => {
    try {
      await fetch(`${API_BASE}/api/repositories/${id}`, { method: 'DELETE' });
    } catch {
      // Ignore network error
    }
    set((state) => {
      const remaining = state.repositories.filter((r) => r.id !== id);
      return {
        repositories: remaining,
        activeRepoId:
          state.activeRepoId === id ? (remaining[0]?.id ?? null) : state.activeRepoId,
      };
    });
  },
}));
