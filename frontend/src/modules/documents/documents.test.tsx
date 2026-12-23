import { describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ApiClientError, type MaintidocApiClient } from '../../shared/api';
import { AuthProvider } from '../auth';
import { DocumentsCatalogPage, DocumentViewerPage } from './index';

describe('documents module', () => {
  it('filters catalog and shows 403 card when access is denied', async () => {
    const user = userEvent.setup();
    const api = {
      getSession: vi.fn().mockResolvedValue({ subject: 'demo-tech-a', csrf: 'c' }),
      setSession: vi.fn(),
      clearSession: vi.fn(),
      getHealth: vi.fn().mockResolvedValue({ status: 'ready' }),
      listDocuments: vi.fn().mockResolvedValue([
        { source_sha256: 'a'.repeat(64), name: 'Manuel SAN-LAB 2000' },
        { source_sha256: 'b'.repeat(64), name: 'Searchline Excel' },
      ]),
      documentPdfUrl: (sha: string) => `/api/v1/documents/${sha}/pdf`,
    } as unknown as MaintidocApiClient;

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <AuthProvider apiClient={api}>
          <MemoryRouter initialEntries={['/app/documents']}>
            <DocumentsCatalogPage />
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );

    expect(await screen.findByText('Manuel SAN-LAB 2000')).toBeInTheDocument();
    await user.type(screen.getByLabelText('Filtrer les manuels'), 'Searchline');
    expect(screen.queryByText('Manuel SAN-LAB 2000')).not.toBeInTheDocument();
    expect(screen.getByText('Searchline Excel')).toBeInTheDocument();
  });

  it('renders controlled 403 card when listDocuments fails with 403', async () => {
    const api = {
      getSession: vi.fn().mockResolvedValue({ subject: 'demo-tech-a', csrf: 'c' }),
      setSession: vi.fn(),
      clearSession: vi.fn(),
      getHealth: vi.fn().mockResolvedValue({ status: 'ready' }),
      listDocuments: vi.fn().mockRejectedValue(new ApiClientError('Accès refusé', 403, 'ACCESS_DENIED')),
    } as unknown as MaintidocApiClient;

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <AuthProvider apiClient={api}>
          <MemoryRouter initialEntries={['/app/documents']}>
            <DocumentsCatalogPage />
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );

    expect(await screen.findByTestId('access-denied-card')).toBeVisible();
  });

  it('renders deep-linked page, element badge, and CSP-safe SVG bbox overlay without inline styles', async () => {
    const sha = 'a'.repeat(64);
    const api = {
      getSession: vi.fn().mockResolvedValue({ subject: 'demo-tech-a', csrf: 'c' }),
      setSession: vi.fn(),
      clearSession: vi.fn(),
      getHealth: vi.fn().mockResolvedValue({ status: 'ready' }),
      listDocuments: vi.fn().mockResolvedValue([{ source_sha256: sha, name: 'Manuel SAN-LAB 2000', page_count: 12 }]),
      documentPageUrl: (s: string, p: number) => `/api/v1/documents/${s}/pages/${p}`,
      documentPdfUrl: (s: string) => `/api/v1/documents/${s}/pdf`,
    } as unknown as MaintidocApiClient;

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const { container } = render(
      <QueryClientProvider client={qc}>
        <AuthProvider apiClient={api}>
          <MemoryRouter initialEntries={[`/app/documents/${sha}?page=5&element=FIG-04&bbox=0.1,0.2,0.6,0.7`]}>
            <Routes>
              <Route path="/app/documents/:id" element={<DocumentViewerPage />} />
            </Routes>
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );

    await waitFor(() => {
      expect(screen.getByTestId('viewer-page-badge')).toHaveTextContent('Page 5 / 12');
    });
    expect(screen.getByTestId('viewer-element-badge')).toHaveTextContent('FIG-04');
    expect(screen.getByTestId('document-bbox-overlay')).toBeInTheDocument();
    // Strict WEB_CSP: zero inline style attributes anywhere in the viewer
    expect(container.querySelector('[style]')).toBeNull();
  });
});
