# ATLAS Architecture

## System Overview

1. **Frontend (`src/`)**: React 19 + TypeScript + Tailwind CSS v4 + Zustand + React Router + Three.js/R3F + GSAP + Framer Motion. Route-level code splitting lazy-loads Map, Trace, Intelligence, and Learn.
2. **Backend (`backend/app/`)**: FastAPI + SQLAlchemy (PostgreSQL in production, SQLite fallback in local dev) with request correlation IDs and structured logging.
3. **Ingestion Engine (`ingestion/`)**: GitHub REST + shell-free `git clone` and secure ZIP extraction, `.gitignore`-aware scanning, SHA-256 hashing, and language/framework detection.
4. **Code Intelligence (`analysis/`)**: Tree-sitter multi-language AST parsing, import/call relationship extraction, architecture layer detection, and NetworkX graph metrics.
5. **AI & Retrieval (`ai/`, `embeddings/`, `retrieval/`, `rag/`)**: Code-aware chunking, Ollama `nomic-embed-text` embeddings, FAISS vector search, SQLite FTS5 keyword search, RRF hybrid ranking, OpenRouter model routing, and citation validation.
6. **Visual & Learning (`visualization/`, `tracing/`, `learning/`)**: 3D zone-based spatial layout, static execution-flow inference, learning path generation, walkthroughs, and quiz evaluation.
