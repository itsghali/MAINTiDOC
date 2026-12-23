import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes, useLocation } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import type { MaintidocApiClient, VerifiedEvidence } from '../../shared/api';
import { useUiContextStore } from '../../shared/store';
import { AuthProvider } from '../auth';
import { CitationBadge, CitationPanel } from './index';

function LocationProbe() {
  const loc = useLocation();
  return <div data-testid="location-probe">{loc.pathname + loc.search}</div>;
}

describe('citations module', () => {
  it('opens side panel with excerpt and thumbnail, then deep-links to manual page/element/bbox', async () => {
    const user = userEvent.setup();
    useUiContextStore.getState().resetSessionUi();

    const api = {
      getSession: vi.fn().mockResolvedValue({ subject: 'demo-tech-a', csrf: 'csrf-1' }),
      setSession: vi.fn(),
      clearSession: vi.fn(),
      getHealth: vi.fn().mockResolvedValue({ status: 'ready' }),
      documentPageUrl: (sha: string, page: number) => `/api/v1/documents/${sha}/pages/${page}`,
    } as unknown as MaintidocApiClient;

    const evidence: VerifiedEvidence = {
      evidence_id: 'E1',
      page: 7,
      document_id: 'SAN-LAB-2000-MAN',
      source_sha256: 'a'.repeat(64),
      kind: 'visual',
      text: 'Voyant orange : alarme AL-01.',
      element_id: 'FIG-04',
      bbox: [0.1, 0.2, 0.5, 0.6],
    };

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <AuthProvider apiClient={api}>
          <MemoryRouter initialEntries={['/app/assistant']}>
            <Routes>
              <Route
                path="/app/assistant"
                element={
                  <>
                    <CitationBadge evidence={evidence} />
                    <CitationPanel />
                  </>
                }
              />
              <Route path="/app/documents/:id" element={<LocationProbe />} />
            </Routes>
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );

    await user.click(screen.getByRole('button', { name: /E1 · page 7/ }));
    expect(screen.getByTestId('citation-panel')).toBeVisible();
    expect(screen.getByText('Voyant orange : alarme AL-01.')).toBeInTheDocument();
    expect(screen.getByRole('img', { name: /Page 7/ })).toHaveAttribute(
      'src',
      `/api/v1/documents/${'a'.repeat(64)}/pages/7`
    );

    await user.click(screen.getByTestId('open-in-manual-btn'));
    expect(screen.getByTestId('location-probe')).toHaveTextContent(
      `/app/documents/${'a'.repeat(64)}?page=7&element=FIG-04&bbox=0.1%2C0.2%2C0.5%2C0.6`
    );
  });

  it('does not close CitationPanel on Escape when an open modal dialog is active', async () => {
    const user = userEvent.setup();
    useUiContextStore.getState().resetSessionUi();
    const api = {
      getSession: vi.fn().mockResolvedValue({ subject: 'demo-tech-a', csrf: 'csrf-1' }),
      setSession: vi.fn(),
      clearSession: vi.fn(),
      getHealth: vi.fn().mockResolvedValue({ status: 'ready' }),
      documentPageUrl: (sha: string, page: number) => `/api/v1/documents/${sha}/pages/${page}`,
    } as unknown as MaintidocApiClient;
    const evidence: VerifiedEvidence = {
      evidence_id: 'E1',
      page: 2,
      document_id: 'MAN-01',
      source_sha256: 'a'.repeat(64),
      kind: 'text',
      text: 'Extrait',
    };
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <AuthProvider apiClient={api}>
          <MemoryRouter initialEntries={['/app/assistant']}>
            <CitationBadge evidence={evidence} />
            <CitationPanel />
            <dialog open>Modal</dialog>
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );
    await user.click(screen.getByRole('button', { name: /E1 · page 2/ }));
    expect(screen.getByTestId('citation-panel')).toBeVisible();
    await user.keyboard('{Escape}');
    expect(screen.getByTestId('citation-panel')).toBeVisible();
  });
});
