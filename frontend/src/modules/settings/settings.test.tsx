import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import type { MaintidocApiClient } from '../../shared/api';
import { useUiContextStore } from '../../shared/store';
import { AuthProvider } from '../auth';
import { SettingsPage } from './index';

describe('settings module', () => {
  it('displays profile info and toggles high contrast in memory without localStorage writes', async () => {
    const user = userEvent.setup();
    useUiContextStore.getState().setHighContrast(false);
    const api = {
      getSession: vi.fn().mockResolvedValue({ subject: 'demo-tech-a', csrf: 'c' }),
      setSession: vi.fn(),
      clearSession: vi.fn(),
      getHealth: vi.fn().mockResolvedValue({ status: 'ready' }),
    } as unknown as MaintidocApiClient;

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <AuthProvider apiClient={api}>
          <SettingsPage />
        </AuthProvider>
      </QueryClientProvider>
    );

    expect(await screen.findByTestId('settings-subject')).toHaveTextContent('demo-tech-a');
    const toggle = screen.getByRole('checkbox');
    expect(toggle).not.toBeChecked();
    await user.click(toggle);
    expect(useUiContextStore.getState().highContrast).toBe(true);
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
    useUiContextStore.getState().setHighContrast(false);
  });
});
