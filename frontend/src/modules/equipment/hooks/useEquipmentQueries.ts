import { useQuery } from '@tanstack/react-query';
import { ApiClientError, queryKeys } from '../../../shared/api';
import { useAuth } from '../../auth';

/**
 * Queries equipment IDs on which the user may create a ticket.
 * Returns null if ticket creation is disabled (404) or forbidden (403);
 * preserves previous data during transient maintenance outages (503).
 */
export function useTicketEquipmentQuery() {
  const { api, session } = useAuth();
  return useQuery<string[] | null>({
    queryKey: queryKeys.ticketEquipment,
    queryFn: async () => {
      try {
        const result = await api.getTicketEquipment();
        return result.equipment;
      } catch (err) {
        if (err instanceof ApiClientError && (err.status === 403 || err.status === 404)) {
          return null;
        }
        throw err;
      }
    },
    enabled: Boolean(session),
    retry: false,
    staleTime: 30_000,
  });
}

export function useEquipmentHistoryQuery(equipmentId: string) {
  const { api, session } = useAuth();
  return useQuery({
    queryKey: queryKeys.equipmentHistory(equipmentId),
    queryFn: () => api.getEquipmentHistory(equipmentId),
    enabled: Boolean(session && equipmentId.trim()),
    retry: false,
    staleTime: 0,
  });
}

export function useEquipmentTicketsQuery(equipmentId: string) {
  const { api, session } = useAuth();
  return useQuery({
    queryKey: queryKeys.equipmentTickets(equipmentId),
    queryFn: () => api.getEquipmentTickets(equipmentId),
    enabled: Boolean(session && equipmentId.trim()),
    retry: false,
    staleTime: 0,
  });
}
