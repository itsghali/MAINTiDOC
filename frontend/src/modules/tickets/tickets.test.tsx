import { useState } from 'react';
import { describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import type { MaintidocApiClient, TicketDraftPreview } from '../../shared/api';
import type { TicketFlow } from '../auth';
import { TicketCard } from './index';

const INITIAL_PREVIEW: TicketDraftPreview = {
  draft_id: 'd'.repeat(32),
  revision: 0,
  ticket: {
    equipment_id: 'SAN-LAB-2000',
    title: 'Alarme voyant orange',
    description: 'Alarme AL-01 [E1]',
  },
  content_sha256: 'c'.repeat(64),
  authority_epoch: 1,
};

function TicketHarness({ api }: { api: MaintidocApiClient }) {
  const [flow, setFlow] = useState<TicketFlow | undefined>({ preview: INITIAL_PREVIEW });
  return (
    <TicketCard
      api={api}
      turnId="t1"
      answerVisible
      proposable
      creatable={['SAN-LAB-2000']}
      equipmentId="SAN-LAB-2000"
      onEquipment={vi.fn()}
      flow={flow}
      onFlow={(_id, next) => setFlow(next ?? undefined)}
      onCreated={vi.fn()}
      onDenied={vi.fn()}
    />
  );
}

describe('tickets module', () => {
  it('flags revalidation on edit, displays exact preview in dialog, and approves to receipt', async () => {
    const user = userEvent.setup();
    const updatedPreview: TicketDraftPreview = {
      ...INITIAL_PREVIEW,
      revision: 1,
      ticket: { ...INITIAL_PREVIEW.ticket, title: 'Alarme voyant orange — vérifiée' },
    };

    const api = {
      editTicketDraft: vi.fn().mockResolvedValue(updatedPreview),
      listOpenTickets: vi.fn().mockResolvedValue({ equipment_id: 'SAN-LAB-2000', demo_fictional: true, tickets: [] }),
      approveTicketDraft: vi.fn().mockResolvedValue({
        equipment_id: 'SAN-LAB-2000',
        demo_fictional: true,
        replayed: false,
        ticket: {
          ticket_id: 'DEMO-TICK-99',
          title: updatedPreview.ticket.title,
          description: updatedPreview.ticket.description,
          status: 'open',
        },
      }),
    } as unknown as MaintidocApiClient;

    // jsdom lacks HTMLDialogElement.showModal by default
    HTMLDialogElement.prototype.showModal = vi.fn(function (this: HTMLDialogElement) {
      this.setAttribute('open', '');
    });
    HTMLDialogElement.prototype.close = vi.fn(function (this: HTMLDialogElement) {
      this.removeAttribute('open');
    });

    render(<TicketHarness api={api} />);

    const titleInput = screen.getByLabelText('Titre');
    await user.clear(titleInput);
    await user.type(titleInput, 'Alarme voyant orange — vérifiée');

    expect(screen.getByTestId('revalidation')).toHaveTextContent(
      'Contenu modifié — nouvelle validation requise'
    );

    await user.click(screen.getByRole('button', { name: 'Vérifier et approuver…' }));
    expect(await screen.findByTestId('exact-title')).toHaveTextContent(
      'Alarme voyant orange — vérifiée'
    );

    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Approuver et créer le ticket' })).toBeEnabled();
    });

    await user.click(screen.getByRole('button', { name: 'Approuver et créer le ticket' }));
    expect(await screen.findByTestId('ticket-id')).toHaveTextContent('DEMO-TICK-99');
    expect(api.approveTicketDraft).toHaveBeenCalledWith(updatedPreview);
  });
});
