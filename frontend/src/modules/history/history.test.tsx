import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import type { MaintidocApiClient } from '../../shared/api';
import { useUiContextStore } from '../../shared/store';
import { AuthProvider } from '../auth';
import { HistoryPage, HistoryTimeline } from './index';

describe('history module', () => {
  it('renders chronological records and empty state cleanly', () => {
    const { rerender } = render(<HistoryTimeline records={[]} />);
    expect(screen.getByText('Aucune intervention enregistrée.')).toBeInTheDocument();

    rerender(<HistoryTimeline records={['2026-10-01 — Calibrage capteur', '2026-11-12 — Nettoyage optique']} />);
    expect(screen.getAllByRole('listitem')).toHaveLength(2);
  });

  it('loads equipment history via TanStack Query on HistoryPage', async () => {
    useUiContextStore.getState().setSelectedEquipmentId('SAN-LAB-2000');
    const api = {
      getSession: vi.fn().mockResolvedValue({ subject: 'demo-tech-a', csrf: 'c' }),
      setSession: vi.fn(),
      clearSession: vi.fn(),
      getHealth: vi.fn().mockResolvedValue({ status: 'ready' }),
      getTicketEquipment: vi.fn().mockResolvedValue({ equipment: ['SAN-LAB-2000'] }),
      getEquipmentHistory: vi.fn().mockResolvedValue({
        equipment_id: 'SAN-LAB-2000',
        demo_fictional: true,
        records: ['2026-10-01 — Contrôle annuel'],
      }),
    } as unknown as MaintidocApiClient;

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <AuthProvider apiClient={api}>
          <MemoryRouter initialEntries={['/app/history?equipment=SAN-LAB-2000']}>
            <HistoryPage />
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );

    expect(await screen.findByText('2026-10-01 — Contrôle annuel')).toBeInTheDocument();
  });
});
