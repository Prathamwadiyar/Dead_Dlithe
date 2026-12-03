export type RepoSource = 'github' | 'zip';

export type AnalysisStatus = 'ready' | 'indexing' | 'queued' | 'error';

export interface Repository {
  id: string;
  name: string;
  owner: string;
  fullName: string;
  source: RepoSource;
  url?: string;
  branch: string;
  language: string;
  filesCount: number;
  functionsCount: number;
  lastAnalyzedAt: string;
  status: AnalysisStatus;
  progress?: number;
}

export interface ActivityItem {
  id: string;
  repoId: string;
  repoName: string;
  action: string;
  detail: string;
  timestamp: string;
}

export type AtlasModuleId = 'map' | 'trace' | 'intelligence' | 'learn';
