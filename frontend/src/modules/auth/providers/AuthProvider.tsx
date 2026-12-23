import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react';
import { useQueryClient } from '@tanstack/react-query';
import {
  ApiClientError,
  MaintidocApiClient,
  createJobProgressTransport,
  type HealthStatus,
  type JobProgressMode,
  type JobProgressTransport,
  type SessionInfo,
  type TicketCreationResult,
  type TicketDraftPreview,
} from '../../../shared/api';
import { t } from '../../../shared/i18n';
import { detectPlatform, type PlatformAdapter } from '../../../shared/platform';
import { useUiContextStore } from '../../../shared/store';

/** Kept in memory by the application, never in browser storage. */
export interface TicketFlow {
  preview: TicketDraftPreview;
  receipt?: TicketCreationResult;
  /** Unsaved fields. */
  texts?: { title: string; description: string };
  /** The content differs from the first server draft. */
  changed?: boolean;
  /** An approval was sent and its result is unknown: only the same approval may be sent again. */
  uncertain?: boolean;
}

export interface AuthContextValue {
  api: MaintidocApiClient;
  progressTransport: JobProgressTransport;
  platform: PlatformAdapter;
  session: SessionInfo | null;
  authChecked: boolean;
  reconnecting: boolean;
  status: string;
  setStatus: (message: string) => void;
  healthStatus: HealthStatus['status'] | null;
  healthReason: string | null;
  ticketFlows: Record<string, TicketFlow>;
  setTicketFlow: (turnId: string, flow: TicketFlow | null) => void;
  pendingPhotoFile: File | null;
  setPendingPhotoFile: (file: File | null) => void;
  refreshSession: (loadInitial?: boolean) => Promise<boolean>;
  logout: () => Promise<void>;
  handleError: (err: unknown) => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function formatHealthBadge(status: HealthStatus['status'], reason: string | null): string {
  if (status === 'starting') return t('health.starting');
  if (status === 'warming') return t('health.warming');
  if (status === 'ready') return t('health.ready');
  if (status === 'degraded') {
    switch (reason) {
      case 'MEMORY_HEADROOM_STAGED':
      case 'LOW_COMMIT_LEGACY_GUARD':
        return t('health.degraded.memory');
      case 'MODEL_UNAVAILABLE':
        return t('health.degraded.model');
      case 'STORAGE_UNAVAILABLE':
        return t('health.degraded.storage');
      case 'INVALID_CONFIG':
        return t('health.degraded.config');
      case 'RESIDENCY_LOST':
        return t('health.degraded.residency');
      case 'RESOURCE_LIMIT':
        return t('health.degraded.resource');
      case 'PREWARM_FAILED':
        return t('health.degraded.prewarm');
      default:
        return reason ? t('health.degraded.reason', { reason }) : t('health.degraded.default');
    }
  }
  switch (reason) {
    case 'MEMORY_HEADROOM_UNAVAILABLE':
    case 'MEMORY_ADMISSION_REFUSED':
      return t('health.unavailable.memory');
    case 'RUNTIME_CLOSED':
      return t('health.unavailable.closed');
    default:
      return reason ? t('health.unavailable.reason', { reason }) : t('health.unavailable.default');
  }
}

interface AuthProviderProps {
  children: ReactNode;
  progressMode?: JobProgressMode;
  apiClient?: MaintidocApiClient;
}

export function AuthProvider({ children, progressMode = 'polling', apiClient }: AuthProviderProps) {
  const queryClient = useQueryClient();
  const platform = useMemo(() => detectPlatform(), []);
  const resetSessionUi = useUiContextStore((s) => s.resetSessionUi);

  const [session, setSession] = useState<SessionInfo | null>(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [reconnecting, setReconnecting] = useState(false);
  const [status, setStatus] = useState('');
  const [healthStatus, setHealthStatus] = useState<HealthStatus['status'] | null>(null);
  const [healthReason, setHealthReason] = useState<string | null>(null);
  const [ticketFlows, setTicketFlows] = useState<Record<string, TicketFlow>>({});
  const [pendingPhotoFile, setPendingPhotoFile] = useState<File | null>(null);

  // Whose tickets are in memory. They survive a connection loss, not a logout or another account.
  const ticketOwnerRef = useRef<string | null>(null);

  const resetAuthenticatedState = useCallback(
    (connectionLost = false) => {
      setSession(null);
      setHealthStatus(null);
      setHealthReason(null);
      queryClient.clear();
      if (!connectionLost) {
        ticketOwnerRef.current = null;
        setTicketFlows({});
        setPendingPhotoFile(null);
        setStatus('');
        resetSessionUi();
      } else {
        // Hide any open citation panel during connection loss, keep owner-bound ticket flows
        useUiContextStore.getState().closeCitation();
      }
      setReconnecting(connectionLost && ticketOwnerRef.current !== null);
    },
    [queryClient, resetSessionUi]
  );

  const api = useMemo(
    () =>
      apiClient ??
      new MaintidocApiClient(() => {
        resetAuthenticatedState(false);
      }),
    [apiClient, resetAuthenticatedState]
  );

  const progressTransport = useMemo(
    () => createJobProgressTransport(api, progressMode),
    [api, progressMode]
  );

  const handleError = useCallback((err: unknown) => {
    if (err instanceof DOMException && err.name === 'AbortError') return;
    if (err instanceof ApiClientError) {
      if (err.status === 403 || err.status === 503) {
        useUiContextStore.getState().closeCitation();
      }
      setStatus(err.message);
      return;
    }
    if (err instanceof Error && err.message) {
      setStatus(err.message);
      return;
    }
    setStatus(t('notice.generic_error'));
  }, []);

  const refreshSession = useCallback(
    async (_loadInitial = false) => {
      try {
        const info = await api.getSession();
        if (ticketOwnerRef.current !== null && ticketOwnerRef.current !== info.subject) {
          // Another account signed in from another tab: nothing of the previous one stays.
          api.clearSession();
          resetAuthenticatedState(false);
        }
        ticketOwnerRef.current = info.subject;
        setReconnecting(false);
        api.setSession(info.csrf);
        setSession((prev) =>
          prev && prev.subject === info.subject && prev.csrf === info.csrf ? prev : info
        );
        setAuthChecked(true);
        return true;
      } catch (err) {
        api.clearSession();
        resetAuthenticatedState(
          err instanceof ApiClientError && (err.status === 0 || err.status >= 500)
        );
        setAuthChecked(true);
        if (err instanceof ApiClientError && err.status !== 401) {
          setStatus(err.message);
        }
        return false;
      }
    },
    [api, resetAuthenticatedState]
  );

  useEffect(() => {
    void refreshSession(true);
  }, [refreshSession]);

  useEffect(() => {
    if (!reconnecting) return;
    const interval = window.setInterval(() => void refreshSession(true), 15_000);
    return () => window.clearInterval(interval);
  }, [reconnecting, refreshSession]);

  const sessionSubject = session?.subject ?? null;

  useEffect(() => {
    if (!sessionSubject) return;
    const onVisibility = () => {
      if (!document.hidden) {
        void refreshSession(false);
      }
    };
    document.addEventListener('visibilitychange', onVisibility);
    const interval = window.setInterval(() => {
      void refreshSession(false);
    }, 15_000);
    return () => {
      document.removeEventListener('visibilitychange', onVisibility);
      window.clearInterval(interval);
    };
  }, [sessionSubject, refreshSession]);

  useEffect(() => {
    if (!sessionSubject) return;
    let cancelled = false;
    let timer: number | undefined;
    const checkHealth = async () => {
      try {
        const res = await api.getHealth();
        if (cancelled) return;
        setHealthStatus(res.status);
        if (res.status === 'degraded' || res.status === 'unavailable') {
          try {
            const runtime = await api.getRuntimeStatus();
            if (!cancelled) {
              setHealthReason(runtime.readiness?.reason ?? null);
            }
          } catch {
            if (!cancelled) {
              setHealthReason(null);
            }
          }
        } else {
          setHealthReason(null);
        }
        if (res.status === 'starting' || res.status === 'warming') {
          timer = window.setTimeout(() => void checkHealth(), 5_000);
        } else if (res.status === 'degraded' || res.status === 'unavailable') {
          timer = window.setTimeout(() => void checkHealth(), 30_000);
        }
      } catch {
        // Ignore transient health probe errors; regular requests enforce auth/availability.
      }
    };
    void checkHealth();
    return () => {
      cancelled = true;
      if (timer !== undefined) {
        window.clearTimeout(timer);
      }
    };
  }, [api, sessionSubject]);

  const setTicketFlow = useCallback((turnId: string, flow: TicketFlow | null) => {
    setTicketFlows(({ [turnId]: _previous, ...others }) =>
      flow ? { ...others, [turnId]: flow } : others
    );
  }, []);

  const logout = useCallback(async () => {
    try {
      await api.logout();
      resetAuthenticatedState(false);
      setStatus(t('app.logout_done'));
    } catch (err) {
      resetAuthenticatedState(false);
      handleError(err);
    }
  }, [api, handleError, resetAuthenticatedState]);

  const value = useMemo<AuthContextValue>(
    () => ({
      api,
      progressTransport,
      platform,
      session,
      authChecked,
      reconnecting,
      status,
      setStatus,
      healthStatus,
      healthReason,
      ticketFlows,
      setTicketFlow,
      pendingPhotoFile,
      setPendingPhotoFile,
      refreshSession,
      logout,
      handleError,
    }),
    [
      api,
      progressTransport,
      platform,
      session,
      authChecked,
      reconnecting,
      status,
      healthStatus,
      healthReason,
      ticketFlows,
      setTicketFlow,
      pendingPhotoFile,
      refreshSession,
      logout,
      handleError,
    ]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return ctx;
}
