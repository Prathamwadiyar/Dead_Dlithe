import { useCallback, useEffect, useState } from 'react';
import { BookOpen, CheckCircle2, Circle, Code2, HelpCircle, Sparkles } from 'lucide-react';
import { useAtlasStore } from '../store/useAtlasStore';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

interface LearningModule {
  id: string;
  order_index: number;
  title: string;
  description: string;
  relevant_files: string[];
  estimated_minutes: number;
  is_completed: boolean;
}

interface LearningPath {
  id: string;
  title: string;
  objective: string;
  difficulty: string;
  modules: LearningModule[];
}

interface QuizQuestion {
  id: string;
  question_text: string;
  options: string[];
  file_path: string;
}

export function AtlasLearnPage() {
  const { repositories, activeRepoId } = useAtlasStore();
  const activeRepo = repositories.find((r) => r.id === activeRepoId) ?? repositories[0];

  const [tab, setTab] = useState<'paths' | 'walkthrough' | 'quiz'>('paths');
  const [paths, setPaths] = useState<LearningPath[]>([]);
  const [progress, setProgress] = useState<{
    completed_modules: number;
    total_modules: number;
    latest_quiz_score: string | null;
  } | null>(null);
  const [recommendations, setRecommendations] = useState<string[]>([]);

  // Walkthrough state
  const [walkFile, setWalkFile] = useState('');
  const [walkLevel, setWalkLevel] = useState<'beginner' | 'intermediate' | 'advanced'>('intermediate');
  const [walkData, setWalkData] = useState<{
    code: string;
    annotations: { start_line: number; end_line: number; symbol_name: string; explanation: string }[];
  } | null>(null);

  // Quiz state
  const [quiz, setQuiz] = useState<{ id: string; title: string; questions: QuizQuestion[] } | null>(null);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [quizResult, setQuizResult] = useState<{ score: number; total_questions: number } | null>(null);

  const loadLearnData = useCallback(async () => {
    if (!activeRepo) return;
    try {
      const [pRes, progRes, recRes] = await Promise.all([
        fetch(`${API_BASE}/api/repositories/${activeRepo.id}/learn/paths`),
        fetch(`${API_BASE}/api/repositories/${activeRepo.id}/learn/progress`),
        fetch(`${API_BASE}/api/repositories/${activeRepo.id}/learn/recommendations`),
      ]);
      if (pRes.ok) {
        const d = await pRes.json();
        setPaths(d.paths || []);
      }
      if (progRes.ok) setProgress(await progRes.json());
      if (recRes.ok) {
        const r = await recRes.json();
        setRecommendations(r.recommendations || []);
      }
    } catch {
      // Backend offline
    }
  }, [activeRepo]);

  useEffect(() => {
    loadLearnData();
  }, [loadLearnData]);

  async function handleGeneratePath() {
    if (!activeRepo) return;
    const res = await fetch(`${API_BASE}/api/repositories/${activeRepo.id}/learn/paths/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ objective: 'Master repository architecture', difficulty: 'intermediate' }),
    });
    if (res.ok) loadLearnData();
  }

  async function handleCompleteModule(pathId: string, moduleId: string) {
    await fetch(`${API_BASE}/api/learn/paths/${pathId}/modules/${moduleId}/complete`, {
      method: 'POST',
    });
    loadLearnData();
  }

  async function handleStartWalkthrough(filePath?: string) {
    const target = filePath || walkFile.trim();
    if (!activeRepo || !target) return;
    setWalkFile(target);
    setTab('walkthrough');
    const res = await fetch(`${API_BASE}/api/repositories/${activeRepo.id}/learn/walkthrough`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ file_path: target, level: walkLevel }),
    });
    if (res.ok) setWalkData(await res.json());
  }

  async function handleGenerateQuiz() {
    if (!activeRepo) return;
    setQuizResult(null);
    setAnswers({});
    const res = await fetch(`${API_BASE}/api/repositories/${activeRepo.id}/learn/quizzes/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ difficulty: 'intermediate' }),
    });
    if (res.ok) setQuiz(await res.json());
  }

  async function handleSubmitQuiz() {
    if (!quiz) return;
    const res = await fetch(`${API_BASE}/api/learn/quizzes/${quiz.id}/attempts`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ answers }),
    });
    if (res.ok) {
      setQuizResult(await res.json());
      loadLearnData();
    }
  }

  if (!activeRepo) {
    return (
      <div className="rounded-xl border border-dashed border-white/[0.12] px-6 py-16 text-center">
        <BookOpen className="mx-auto h-5 w-5 text-zinc-500" />
        <p className="mt-3 text-sm font-medium text-zinc-200">No repository selected</p>
        <p className="mt-1 text-xs text-zinc-500">Connect a repository to start learning.</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 border-b border-white/[0.08] pb-5 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-lg font-semibold tracking-tight text-white">ATLAS Learn</h1>
          <p className="font-mono text-xs text-zinc-500">
            {activeRepo.fullName}
            {progress
              ? ` · ${progress.completed_modules}/${progress.total_modules} modules · Quiz: ${
                  progress.latest_quiz_score ?? '—'
                }`
              : ''}
          </p>
        </div>

        <div className="flex items-center gap-1 rounded-lg border border-white/[0.08] bg-white/[0.02] p-1">
          {(
            [
              { id: 'paths', label: 'Learning Path', icon: BookOpen },
              { id: 'walkthrough', label: 'Walkthrough', icon: Code2 },
              { id: 'quiz', label: 'Quiz', icon: HelpCircle },
            ] as const
          ).map((t) => {
            const Icon = t.icon;
            return (
              <button
                key={t.id}
                type="button"
                onClick={() => setTab(t.id)}
                className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                  tab === t.id ? 'bg-white/[0.1] text-white' : 'text-zinc-400 hover:text-zinc-200'
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                <span>{t.label}</span>
              </button>
            );
          })}
        </div>
      </div>

      {recommendations.length > 0 && (
        <div className="flex items-center gap-2.5 rounded-lg border border-white/[0.08] bg-white/[0.02] px-4 py-2.5 text-xs text-zinc-300">
          <Sparkles className="h-3.5 w-3.5 shrink-0 text-[#60a5fa]" />
          <span>{recommendations[0]}</span>
        </div>
      )}

      {tab === 'paths' && (
        <div className="space-y-4">
          <div className="flex justify-end">
            <button
              type="button"
              onClick={handleGeneratePath}
              className="rounded-lg bg-white px-4 py-2 text-xs font-semibold text-black transition-opacity hover:opacity-90"
            >
              Generate Learning Path
            </button>
          </div>

          {paths.length === 0 ? (
            <div className="rounded-xl border border-white/[0.08] bg-[#0c0d0f] p-10 text-center text-xs text-zinc-500">
              No learning paths generated yet. Click <span className="text-zinc-300">Generate Learning Path</span> above.
            </div>
          ) : (
            paths.map((p) => (
              <div key={p.id} className="space-y-3 rounded-xl border border-white/[0.08] bg-[#0c0d0f] p-5">
                <h2 className="text-sm font-semibold text-white">{p.title}</h2>
                <div className="divide-y divide-white/[0.06]">
                  {p.modules.map((m) => (
                    <div key={m.id} className="flex items-start justify-between gap-4 py-3.5">
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <button
                            type="button"
                            onClick={() => handleCompleteModule(p.id, m.id)}
                            aria-label="Mark module complete"
                          >
                            {m.is_completed ? (
                              <CheckCircle2 className="h-4 w-4 text-[#3b82f6]" />
                            ) : (
                              <Circle className="h-4 w-4 text-zinc-600 hover:text-zinc-400" />
                            )}
                          </button>
                          <span className="text-xs font-medium text-white">
                            {m.order_index}. {m.title}
                          </span>
                          <span className="font-mono text-[10px] text-zinc-500">
                            {m.estimated_minutes}m
                          </span>
                        </div>
                        <p className="pl-6 text-xs text-zinc-400">{m.description}</p>
                        {m.relevant_files.length > 0 && (
                          <div className="flex flex-wrap gap-1.5 pl-6 pt-1">
                            {m.relevant_files.map((rf) => (
                              <button
                                key={rf}
                                type="button"
                                onClick={() => handleStartWalkthrough(rf)}
                                className="rounded bg-white/[0.04] px-2 py-0.5 font-mono text-[10px] text-[#60a5fa] hover:bg-white/[0.08]"
                              >
                                {rf}
                              </button>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {tab === 'walkthrough' && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            <input
              type="text"
              value={walkFile}
              onChange={(e) => setWalkFile(e.target.value)}
              placeholder="Enter file path (e.g. app/main.py)..."
              className="flex-1 rounded-lg border border-white/[0.1] bg-[#0c0d0f] px-3 py-2 font-mono text-xs text-white placeholder-zinc-500 focus:border-[#3b82f6] focus:outline-none"
            />
            {(['beginner', 'intermediate', 'advanced'] as const).map((lvl) => (
              <button
                key={lvl}
                type="button"
                onClick={() => setWalkLevel(lvl)}
                className={`rounded-lg px-3 py-2 text-xs capitalize ${
                  walkLevel === lvl ? 'bg-white/[0.1] text-white' : 'text-zinc-500 hover:text-zinc-300'
                }`}
              >
                {lvl}
              </button>
            ))}
            <button
              type="button"
              onClick={() => handleStartWalkthrough()}
              className="rounded-lg bg-white px-4 py-2 text-xs font-semibold text-black"
            >
              Explain File
            </button>
          </div>

          {walkData && (
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
              <pre className="max-h-[60vh] overflow-auto rounded-xl border border-white/[0.08] bg-[#0c0d0f] p-4 font-mono text-xs leading-relaxed text-zinc-300 lg:col-span-7">
                {walkData.code}
              </pre>
              <div className="space-y-3 rounded-xl border border-white/[0.08] bg-[#0c0d0f] p-4 lg:col-span-5">
                <p className="text-xs font-medium uppercase tracking-wider text-zinc-500">
                  Line-by-Line Annotations
                </p>
                {walkData.annotations.length === 0 ? (
                  <p className="text-xs text-zinc-500">No symbols extracted for this file.</p>
                ) : (
                  walkData.annotations.map((a, i) => (
                    <div key={i} className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-3">
                      <p className="font-mono text-[11px] text-[#60a5fa]">
                        Lines {a.start_line}-{a.end_line} · {a.symbol_name}
                      </p>
                      <p className="mt-1 text-xs text-zinc-300">{a.explanation}</p>
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {tab === 'quiz' && (
        <div className="space-y-4">
          <div className="flex justify-end">
            <button
              type="button"
              onClick={handleGenerateQuiz}
              className="rounded-lg bg-white px-4 py-2 text-xs font-semibold text-black"
            >
              Generate Repository Quiz
            </button>
          </div>

          {quiz && (
            <div className="space-y-4 rounded-xl border border-white/[0.08] bg-[#0c0d0f] p-5">
              <h2 className="text-sm font-semibold text-white">{quiz.title}</h2>
              {quiz.questions.map((q, idx) => (
                <div key={q.id} className="space-y-2 border-t border-white/[0.06] pt-4">
                  <p className="text-xs font-medium text-zinc-200">
                    {idx + 1}. {q.question_text}
                  </p>
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                    {q.options.map((opt, optIdx) => (
                      <button
                        key={optIdx}
                        type="button"
                        onClick={() => setAnswers((prev) => ({ ...prev, [q.id]: optIdx }))}
                        className={`rounded-lg border px-3 py-2 text-left font-mono text-xs transition-colors ${
                          answers[q.id] === optIdx
                            ? 'border-[#3b82f6] bg-[#3b82f6]/15 text-white'
                            : 'border-white/[0.08] bg-white/[0.02] text-zinc-400 hover:text-zinc-200'
                        }`}
                      >
                        {opt}
                      </button>
                    ))}
                  </div>
                </div>
              ))}

              <div className="flex items-center justify-between pt-2">
                {quizResult ? (
                  <p className="font-mono text-xs text-[#60a5fa]">
                    Score: {quizResult.score} / {quizResult.total_questions}
                  </p>
                ) : (
                  <span />
                )}
                <button
                  type="button"
                  onClick={handleSubmitQuiz}
                  className="rounded-lg bg-white px-4 py-2 text-xs font-semibold text-black"
                >
                  Submit Answers
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
