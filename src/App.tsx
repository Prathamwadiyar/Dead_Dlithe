import { lazy, Suspense } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { LandingPage } from './pages/LandingPage';
import { AppShell } from './components/app/AppShell';
import { DashboardOverview } from './pages/DashboardOverview';

const AtlasMapPage = lazy(() =>
  import('./pages/AtlasMapPage').then((m) => ({ default: m.AtlasMapPage }))
);
const AtlasTracePage = lazy(() =>
  import('./pages/AtlasTracePage').then((m) => ({ default: m.AtlasTracePage }))
);
const IntelligencePage = lazy(() =>
  import('./pages/IntelligencePage').then((m) => ({ default: m.IntelligencePage }))
);
const AtlasLearnPage = lazy(() =>
  import('./pages/AtlasLearnPage').then((m) => ({ default: m.AtlasLearnPage }))
);

function RouteFallback() {
  return (
    <div className="flex h-64 items-center justify-center font-mono text-xs text-zinc-500">
      Loading module...
    </div>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />

        <Route path="/app" element={<AppShell />}>
          <Route index element={<DashboardOverview />} />
          <Route
            path="map"
            element={
              <Suspense fallback={<RouteFallback />}>
                <AtlasMapPage />
              </Suspense>
            }
          />
          <Route
            path="trace"
            element={
              <Suspense fallback={<RouteFallback />}>
                <AtlasTracePage />
              </Suspense>
            }
          />
          <Route
            path="intelligence"
            element={
              <Suspense fallback={<RouteFallback />}>
                <IntelligencePage />
              </Suspense>
            }
          />
          <Route
            path="learn"
            element={
              <Suspense fallback={<RouteFallback />}>
                <AtlasLearnPage />
              </Suspense>
            }
          />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
