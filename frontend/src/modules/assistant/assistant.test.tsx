import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import type { MaintidocApiClient, Turn } from '../../shared/api';
import { AuthProvider } from '../auth';
import { TurnCard } from './index';

function makeApi(): MaintidocApiClient {
  return {
    getSession: vi.fn().mockResolvedValue({ subject: 'demo-tech-a', csrf: 'c' }),
    setSession: vi.fn(),
    clearSession: vi.fn(),
    getHealth: vi.fn().mockResolvedValue({ status: 'ready' }),
    documentPageUrl: (s: string, p: number) => `/api/v1/documents/${s}/pages/${p}`,
  } as unknown as MaintidocApiClient;
}

describe('assistant module', () => {
  it('visually separates FR-015 established claims, visual observations, and unconfirmed hypotheses', () => {
    const turn: Turn = {
      turn_id: 'turn-1',
      sequence: 1,
      request_id: 'req-12345678',
      channel: 'web',
      question: 'Analyser le voyant orange',
      transient_image_refs: [],
      state: 'complete',
      created_at: 1,
      updated_at: 2,
      verified_answer: {
        session_id: 's'.repeat(32),
        budget: {},
        answer: {
          decision: 'answer',
          claims: [
            {
              statement: 'Alarme **AL-01** <script>alert(1)</script> active.',
              source_id: 'E1',
              quote: 'Voyant orange : AL-01.',
            },
          ],
          observations: ['LED orange fixe visible en façade.'],
          hypotheses: ['Encrassement possible du filtre amont.'],
          clarification: '',
          photo_status: 'readable_identified',
        },
        evidence: [
          {
            evidence_id: 'E1',
            page: 5,
            document_id: 'SAN-LAB-2000',
            source_sha256: 'a'.repeat(64),
            kind: 'text',
            text: 'Voyant orange : AL-01.',
          },
        ],
      },
    };

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const { container } = render(
      <QueryClientProvider client={qc}>
        <AuthProvider apiClient={makeApi()}>
          <MemoryRouter>
            <TurnCard
              conversationId="c1"
              turn={turn}
              hasPendingTurn={false}
              activeStage={null}
              cancellingTurnId={null}
              ticketEquipment={null}
              equipmentId=""
              onConfirmEquipment={vi.fn()}
              onCancelTurn={vi.fn()}
              onLoadAnswer={vi.fn()}
              onTicketCreated={vi.fn()}
            />
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );

    expect(screen.getByTestId('section-established')).toHaveTextContent('Établi par les sources');
    expect(screen.getByTestId('section-observations')).toHaveTextContent('Observations visuelles');
    expect(screen.getByTestId('section-hypotheses')).toHaveTextContent('Hypothèses non confirmées');
    // XSS payload in claim must never create a <script> node
    expect(container.querySelector('script')).toBeNull();
  });

  it('renders a distinct clarification card when backend requests clarification', () => {
    const turn: Turn = {
      turn_id: 'turn-2',
      sequence: 1,
      request_id: 'req-87654321',
      channel: 'web',
      question: 'Voyant orange ?',
      transient_image_refs: [],
      state: 'complete',
      created_at: 1,
      updated_at: 2,
      verified_answer: {
        session_id: 's'.repeat(32),
        budget: {},
        answer: {
          decision: 'clarify',
          claims: [],
          observations: [],
          hypotheses: [],
          clarification: 'Précisez le modèle d’équipement concerné.',
          photo_status: 'unreadable',
        },
        evidence: [],
      },
    };

    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <AuthProvider apiClient={makeApi()}>
          <MemoryRouter>
            <TurnCard
              conversationId="c1"
              turn={turn}
              hasPendingTurn={false}
              activeStage={null}
              cancellingTurnId={null}
              ticketEquipment={null}
              equipmentId=""
              onConfirmEquipment={vi.fn()}
              onCancelTurn={vi.fn()}
              onLoadAnswer={vi.fn()}
              onTicketCreated={vi.fn()}
            />
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );

    expect(screen.getByTestId('clarification-card')).toHaveTextContent(
      'Précisez le modèle d’équipement concerné.'
    );
  });
});
