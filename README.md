# ATLAS — AI-Powered Software Codebase Analyst

**See Beyond the Code.**

ATLAS is an intelligent software codebase analysis platform that helps developers and students understand complex software repositories through 3D architecture mapping, static execution-flow tracing, hybrid-RAG AI investigation, and guided learning.

## Core Modules

- **ATLAS Map**: Interactive 3D spatial visualization of files, modules, and dependencies (Three.js + React Three Fiber).
- **ATLAS Trace**: Statically inferred feature execution-flow explorer across frontend, API, service, and database layers.
- **ATLAS Intelligence**: Repository-aware Hybrid RAG (FAISS + SQLite FTS5 + Tree-sitter symbols) routed across NVIDIA Nemotron 3.5 Lightning & Nemotron 3 Ultra via OpenRouter.
- **ATLAS Learn**: Personalized learning paths, line-by-line code walkthroughs, and source-grounded comprehension quizzes.

## Local Development

### Frontend
```bash
npm install
npm run dev
```

### Backend
```bash
pip install -r backend/requirements.txt
cd backend
uvicorn app.main:app --reload --port 8000
```

## Testing
```bash
PYTHONPATH=backend python -m pytest backend/tests/ -v
npm run build
```
