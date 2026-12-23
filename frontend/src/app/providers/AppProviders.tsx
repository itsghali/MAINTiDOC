import { useMemo, type ReactNode } from 'react';
import { QueryClientProvider, type QueryClient } from '@tanstack/react-query';
import {
  createAppQueryClient,
  type JobProgressMode,
  type MaintidocApiClient,
} from '../../shared/api';
import { AuthProvider } from '../../modules/auth';

interface AppProvidersProps {
  children: ReactNode;
  queryClient?: QueryClient;
  progressMode?: JobProgressMode;
  apiClient?: MaintidocApiClient;
}

export function AppProviders({
  children,
  queryClient: externalQueryClient,
  progressMode = 'polling',
  apiClient,
}: AppProvidersProps) {
  const queryClient = useMemo(
    () => externalQueryClient ?? createAppQueryClient(),
    [externalQueryClient]
  );

  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider progressMode={progressMode} apiClient={apiClient}>
        {children}
      </AuthProvider>
    </QueryClientProvider>
  );
}
