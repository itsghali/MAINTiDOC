import { describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ApiClientError, type MaintidocApiClient } from '../../shared/api';
import { useUiContextStore } from '../../shared/store';
import { AuthProvider, LoginPage, useAuth } from './index';

function LogoutHarness() {
  const { session, logout } = useAuth();
  if (!session) return <LoginPage />;
  return (
    <div>
      <span data-testid="subject">{session.subject}</span>
      <button type="button" onClick={() => void logout()}>
        Déconnexion
      </button>
    </div>
  );
}

describe('auth module', () => {
  it('renders LoginPage with permanent disclaimer and login CTA when unauthenticated', async () => {
    const api = {
      getSession: vi.fn().mockRejectedValue(new ApiClientError('Connexion nécessaire.', 401, 'AUTHENTICATION_REQUIRED')),
      clearSession: vi.fn(),
      setSession: vi.fn(),
      getHealth: vi.fn(),
      logout: vi.fn(),
    } as unknown as MaintidocApiClient;

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <AuthProvider apiClient={api}>
          <LoginPage />
        </AuthProvider>
      </QueryClientProvider>
    );

    expect(screen.getByTestId('permanent-disclaimer')).toHaveTextContent(
      'Outil d’aide documentaire — ne se substitue pas aux consignes de sécurité ni aux habilitations'
    );
    expect(await screen.findByRole('link', { name: 'Se connecter' })).toHaveAttribute('href', '/auth/login');
  });

  it('clears QueryClient cache and resets Zustand pointers on logout without touching localStorage', async () => {
    const user = userEvent.setup();
    const api = {
      getSession: vi.fn().mockResolvedValue({ subject: 'demo-tech-a', csrf: 'csrf-1' }),
      clearSession: vi.fn(),
      setSession: vi.fn(),
      getHealth: vi.fn().mockResolvedValue({ status: 'ready' }),
      logout: vi.fn().mockResolvedValue(undefined),
    } as unknown as MaintidocApiClient;

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    qc.setQueryData(['documents'], [{ source_sha256: 'abc', name: 'Manual' }]);
    useUiContextStore.getState().setActiveConversationId('conv-1');
    useUiContextStore.getState().setSelectedEquipmentId('SAN-LAB-2000');
    useUiContextStore.getState().setHighContrast(true);

    render(
      <QueryClientProvider client={qc}>
        <AuthProvider apiClient={api}>
          <LogoutHarness />
        </AuthProvider>
      </QueryClientProvider>
    );

    expect(await screen.findByTestId('subject')).toHaveTextContent('demo-tech-a');
    await user.click(screen.getByRole('button', { name: 'Déconnexion' }));

    await waitFor(() => {
      expect(screen.getByRole('link', { name: 'Se connecter' })).toBeInTheDocument();
    });
    expect(qc.getQueryData(['documents'])).toBeUndefined();
    expect(useUiContextStore.getState().activeConversationId).toBeNull();
    expect(useUiContextStore.getState().selectedEquipmentId).toBe('');
    expect(useUiContextStore.getState().highContrast).toBe(true);
    expect(localStorage.length).toBe(0);
    expect(sessionStorage.length).toBe(0);
    // L3: LoginPage preserves high-contrast theme class after logout
    expect(document.querySelector('.login-shell.theme-high-contrast')).not.toBeNull();
    useUiContextStore.getState().setHighContrast(false);
  });
});
