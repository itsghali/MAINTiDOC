import { QueryClient } from '@tanstack/react-query';
import { ApiClientError } from './client';

export const queryKeys = {
  documents: ['documents'] as const,
  conversations: ['conversations'] as const,
  conversation: (id: string) => ['conversation', id] as const,
  health: ['health'] as const,
  ticketEquipment: ['ticket-equipment'] as const,
  equipmentHistory: (equipmentId: string) => ['equipment', equipmentId, 'history'] as const,
  equipmentTickets: (equipmentId: string) => ['equipment', equipmentId, 'tickets'] as const,
};

export function createAppQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        retry: (failureCount, error) => {
          if (error instanceof ApiClientError && [401, 403, 404, 422, 429].includes(error.status)) {
            return false;
          }
          return failureCount < 1;
        },
        refetchOnWindowFocus: false,
        staleTime: 10_000,
      },
      mutations: {
        retry: false,
      },
    },
  });
}
