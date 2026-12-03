import { useState, type FormEvent, type DragEvent } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { FolderArchive, GitBranch, Lock, Upload, X } from 'lucide-react';
import { useAtlasStore } from '../../store/useAtlasStore';

export function ConnectRepoModal() {
  const {
    isConnectModalOpen,
    setConnectModalOpen,
    connectGithubRepository,
    uploadZipRepository,
  } = useAtlasStore();
  const [mode, setMode] = useState<'github' | 'zip'>('github');
  const [repoUrl, setRepoUrl] = useState('');
  const [branch, setBranch] = useState('');
  const [token, setToken] = useState('');
  const [zipFile, setZipFile] = useState<File | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function resetAndClose() {
    setError(null);
    setRepoUrl('');
    setBranch('');
    setToken('');
    setZipFile(null);
    setIsSubmitting(false);
    setConnectModalOpen(false);
  }

  async function handleGithubSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    if (!repoUrl.trim()) {
      setError('Please enter a GitHub repository URL or owner/repo.');
      return;
    }

    setIsSubmitting(true);
    try {
      await connectGithubRepository(repoUrl, branch, token);
      resetAndClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to connect repository.');
      setIsSubmitting(false);
    }
  }

  async function handleZipSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    if (!zipFile) {
      setError('Please select a .zip archive to upload.');
      return;
    }

    setIsSubmitting(true);
    try {
      await uploadZipRepository(zipFile);
      resetAndClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to upload ZIP archive.');
      setIsSubmitting(false);
    }
  }

  function handleDrop(e: DragEvent<HTMLLabelElement>) {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file && file.name.toLowerCase().endsWith('.zip')) {
      setZipFile(file);
      setError(null);
    } else {
      setError('Only .zip archives are supported.');
    }
  }

  return (
    <AnimatePresence>
      {isConnectModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center px-4">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.16 }}
            onClick={resetAndClose}
            className="fixed inset-0 bg-black/75 backdrop-blur-sm"
          />

          <motion.div
            initial={{ opacity: 0, y: 10, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 10, scale: 0.98 }}
            transition={{ duration: 0.18, ease: 'easeOut' }}
            role="dialog"
            aria-label="Connect Repository"
            className="relative z-10 w-full max-w-md overflow-hidden rounded-xl border border-white/[0.12] bg-[#0f1012] p-6 shadow-2xl shadow-black/90"
          >
            <div className="flex items-start justify-between">
              <div>
                <h2 className="text-base font-semibold tracking-tight text-white">
                  Connect Codebase
                </h2>
                <p className="mt-1 text-xs text-zinc-400">
                  Ingest a GitHub repository or upload a local ZIP archive.
                </p>
              </div>
              <button
                type="button"
                onClick={resetAndClose}
                aria-label="Close modal"
                className="rounded-md p-1 text-zinc-500 transition-colors hover:bg-white/[0.06] hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="mt-5 grid grid-cols-2 gap-1 rounded-lg border border-white/[0.08] bg-black/40 p-1">
              <button
                type="button"
                onClick={() => {
                  setMode('github');
                  setError(null);
                }}
                className={`flex items-center justify-center gap-2 rounded-md py-1.5 text-xs font-medium transition-colors ${
                  mode === 'github'
                    ? 'bg-white/[0.09] text-white'
                    : 'text-zinc-400 hover:text-zinc-200'
                }`}
              >
                <GitBranch className="h-3.5 w-3.5" />
                <span>GitHub URL</span>
              </button>
              <button
                type="button"
                onClick={() => {
                  setMode('zip');
                  setError(null);
                }}
                className={`flex items-center justify-center gap-2 rounded-md py-1.5 text-xs font-medium transition-colors ${
                  mode === 'zip'
                    ? 'bg-white/[0.09] text-white'
                    : 'text-zinc-400 hover:text-zinc-200'
                }`}
              >
                <FolderArchive className="h-3.5 w-3.5" />
                <span>ZIP Archive</span>
              </button>
            </div>

            {mode === 'github' ? (
              <form onSubmit={handleGithubSubmit} className="mt-5 space-y-4">
                <div>
                  <label htmlFor="repo-url" className="block text-xs font-medium text-zinc-300">
                    Repository URL
                  </label>
                  <input
                    id="repo-url"
                    type="text"
                    value={repoUrl}
                    onChange={(e) => setRepoUrl(e.target.value)}
                    placeholder="https://github.com/tiangolo/fastapi"
                    className="mt-1.5 w-full rounded-lg border border-white/[0.1] bg-black/50 px-3 py-2 text-sm text-white placeholder-zinc-600 focus:border-[#3b82f6] focus:outline-none"
                  />
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label htmlFor="repo-branch" className="block text-xs font-medium text-zinc-300">
                      Branch (optional)
                    </label>
                    <input
                      id="repo-branch"
                      type="text"
                      value={branch}
                      onChange={(e) => setBranch(e.target.value)}
                      placeholder="default"
                      className="mt-1.5 w-full rounded-lg border border-white/[0.1] bg-black/50 px-3 py-2 font-mono text-xs text-white placeholder-zinc-600 focus:border-[#3b82f6] focus:outline-none"
                    />
                  </div>
                  <div>
                    <label htmlFor="repo-token" className="flex items-center gap-1 text-xs font-medium text-zinc-300">
                      <Lock className="h-3 w-3 text-zinc-500" />
                      <span>Token (private)</span>
                    </label>
                    <input
                      id="repo-token"
                      type="password"
                      value={token}
                      onChange={(e) => setToken(e.target.value)}
                      placeholder="ghp_..."
                      className="mt-1.5 w-full rounded-lg border border-white/[0.1] bg-black/50 px-3 py-2 font-mono text-xs text-white placeholder-zinc-600 focus:border-[#3b82f6] focus:outline-none"
                    />
                  </div>
                </div>

                {error && <p className="text-xs text-red-400">{error}</p>}

                <div className="flex justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={resetAndClose}
                    className="rounded-lg px-3.5 py-2 text-xs font-medium text-zinc-400 transition-colors hover:text-white"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={isSubmitting}
                    className="rounded-lg bg-white px-4 py-2 text-xs font-semibold text-black transition-opacity hover:opacity-90 disabled:opacity-50"
                  >
                    {isSubmitting ? 'Connecting...' : 'Connect & Analyze'}
                  </button>
                </div>
              </form>
            ) : (
              <form onSubmit={handleZipSubmit} className="mt-5 space-y-4">
                <label
                  onDragOver={(e) => {
                    e.preventDefault();
                    setIsDragging(true);
                  }}
                  onDragLeave={() => setIsDragging(false)}
                  onDrop={handleDrop}
                  className={`flex cursor-pointer flex-col items-center justify-center rounded-lg border border-dashed px-4 py-8 text-center transition-colors ${
                    isDragging
                      ? 'border-[#3b82f6] bg-[#3b82f6]/10'
                      : 'border-white/[0.14] bg-black/30 hover:border-white/[0.28]'
                  }`}
                >
                  <Upload className="h-5 w-5 text-zinc-400" />
                  <p className="mt-2.5 text-xs font-medium text-zinc-200">
                    {zipFile ? zipFile.name : 'Drop your .zip archive here, or click to browse'}
                  </p>
                  <p className="mt-1 text-[11px] text-zinc-500">
                    {zipFile
                      ? `${(zipFile.size / (1024 * 1024)).toFixed(2)} MB`
                      : 'Supports any language repository up to 250 MB'}
                  </p>
                  <input
                    type="file"
                    accept=".zip"
                    className="hidden"
                    onChange={(e) => {
                      const file = e.target.files?.[0] ?? null;
                      setZipFile(file);
                      setError(null);
                    }}
                  />
                </label>

                {error && <p className="text-xs text-red-400">{error}</p>}

                <div className="flex justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={resetAndClose}
                    className="rounded-lg px-3.5 py-2 text-xs font-medium text-zinc-400 transition-colors hover:text-white"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={isSubmitting}
                    className="rounded-lg bg-white px-4 py-2 text-xs font-semibold text-black transition-opacity hover:opacity-90 disabled:opacity-50"
                  >
                    {isSubmitting ? 'Uploading...' : 'Upload & Analyze'}
                  </button>
                </div>
              </form>
            )}
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
}
