import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ApiClientError, type MaintidocApiClient } from '../../shared/api';
import { AuthProvider } from '../auth';
import { EquipmentPanel } from './index';

describe('equipment module', () => {
  it('loads equipment history, open tickets, and duplicate warning on explicit confirm', async () => {
    const user = userEvent.setup();
    const api = {
      getSession: vi.fn().mockResolvedValue({ subject: 'demo-tech-a', csrf: 'c' }),
      setSession: vi.fn(),
      clearSession: vi.fn(),
      getHealth: vi.fn().mockResolvedValue({ status: 'ready' }),
      getEquipmentHistory: vi.fn().mockResolvedValue({
        equipment_id: 'SAN-LAB-2000',
        demo_fictional: true,
        records: ['2026-10-01 — Remplacement filtre'],
      }),
      getEquipmentTickets: vi.fn().mockResolvedValue({
        equipment_id: 'SAN-LAB-2000',
        demo_fictional: true,
        tickets: [
          {
            ticket_id: 'DEMO-SAN-T1',
            title: 'Contrôle voyant orange',
            description: 'Vérification initiale',
            status: 'open',
          },
        ],
      }),
    } as unknown as MaintidocApiClient;

    const onConfirm = vi.fn();
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const { rerender } = render(
      <QueryClientProvider client={qc}>
        <AuthProvider apiClient={api}>
          <MemoryRouter>
            <EquipmentPanel equipmentId="" onConfirm={onConfirm} creatable={['SAN-LAB-2000']} />
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );

    await user.type(screen.getByLabelText('Identifiant d’équipement'), 'SAN-LAB-2000');
    await user.click(screen.getByRole('button', { name: 'Confirmer et consulter' }));
    expect(onConfirm).toHaveBeenCalledWith('SAN-LAB-2000');

    rerender(
      <QueryClientProvider client={qc}>
        <AuthProvider apiClient={api}>
          <MemoryRouter>
            <EquipmentPanel equipmentId="SAN-LAB-2000" onConfirm={onConfirm} creatable={['SAN-LAB-2000']} />
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );

    expect(await screen.findByTestId('equipment-context')).toHaveTextContent('DEMO-SAN-T1');
    expect(screen.getByTestId('equipment-context')).toHaveTextContent('Un ticket est déjà ouvert');
    expect(screen.getByText('2026-10-01 — Remplacement filtre')).toBeInTheDocument();
  });

  it('displays controlled 403 alert when access to equipment is refused', async () => {
    const api = {
      getSession: vi.fn().mockResolvedValue({ subject: 'demo-manager-b', csrf: 'c' }),
      setSession: vi.fn(),
      clearSession: vi.fn(),
      getHealth: vi.fn().mockResolvedValue({ status: 'ready' }),
      getEquipmentHistory: vi.fn().mockRejectedValue(new ApiClientError('Accès refusé', 403, 'ACCESS_DENIED')),
      getEquipmentTickets: vi.fn().mockRejectedValue(new ApiClientError('Accès refusé', 403, 'ACCESS_DENIED')),
    } as unknown as MaintidocApiClient;

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <AuthProvider apiClient={api}>
          <MemoryRouter>
            <EquipmentPanel equipmentId="SAN-LAB-2000" onConfirm={vi.fn()} creatable={null} />
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );

    const alert = await screen.findByRole('alert');
    expect(alert).toHaveAttribute('data-kind', 'denied');
    expect(alert).toHaveTextContent('Accès refusé');
  });
});
