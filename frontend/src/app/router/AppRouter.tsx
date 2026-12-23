import { useEffect, useRef } from 'react';
import { HashRouter, Navigate, Route, Routes, useNavigate } from 'react-router-dom';
import { AssistantPage } from '../../modules/assistant';
import { LoginPage, useAuth } from '../../modules/auth';
import { DocumentsCatalogPage, DocumentViewerPage } from '../../modules/documents';
import { EquipmentPage } from '../../modules/equipment';
import { HistoryPage } from '../../modules/history';
import { SettingsPage } from '../../modules/settings';
import { TicketDetailPage, TicketsListPage } from '../../modules/tickets';
import { AppShell } from '../layouts/AppShell';

function SubjectSwitchGuard() {
  const { session } = useAuth();
  const navigate = useNavigate();
  const prevSubjectRef = useRef<string | null>(null);

  useEffect(() => {
    const current = session?.subject ?? null;
    if (prevSubjectRef.current !== null && current !== null && prevSubjectRef.current !== current) {
      // Cross-tab account switch: clear previous account's URL params and location.state
      navigate('/app/assistant', { replace: true, state: null });
    }
    prevSubjectRef.current = current;
  }, [navigate, session?.subject]);

  return null;
}

function ProtectedShell() {
  const { session, authChecked } = useAuth();
  if (!authChecked || !session) {
    return <LoginPage />;
  }
  return <AppShell key={session.subject} />;
}

/**
 * Root landing route ("/"): renders LoginPage when unauthenticated and AppShell + AssistantPage
 * when authenticated without mutating window.location, preserving Keycloak's 303 redirect to "/"
 * and existing live Playwright expectations (waitForURL("${ORIGIN}/") + reload).
 */
function RootEntry() {
  const { session, authChecked } = useAuth();
  if (!authChecked || !session) {
    return <LoginPage />;
  }
  return <AppShell key={session.subject} />;
}

export function AppRoutes() {
  return (
    <>
      <SubjectSwitchGuard />
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/" element={<RootEntry />}>
          <Route index element={<AssistantPage />} />
        </Route>
        <Route path="/app" element={<ProtectedShell />}>
          <Route index element={<Navigate to="/app/assistant" replace />} />
          <Route path="assistant" element={<AssistantPage />} />
          <Route path="documents" element={<DocumentsCatalogPage />} />
          <Route path="documents/:id" element={<DocumentViewerPage />} />
          <Route path="equipment" element={<EquipmentPage />} />
          <Route path="equipment/:id" element={<EquipmentPage />} />
          <Route path="history" element={<HistoryPage />} />
          <Route path="tickets" element={<TicketsListPage />} />
          <Route path="tickets/:id" element={<TicketDetailPage />} />
          <Route path="settings" element={<SettingsPage />} />
        </Route>
        <Route path="*" element={<Navigate to="/app/assistant" replace />} />
      </Routes>
    </>
  );
}

/**
 * HashRouter is used in P08 because FastAPI currently serves index.html only at GET /
 * (zero backend diff). P08b will add SPA fallback routes for /login and /app/*, enabling
 * a one-line switch to BrowserRouter (ADR-036 §4.3).
 */
export function AppRouter() {
  return (
    <HashRouter>
      <AppRoutes />
    </HashRouter>
  );
}
