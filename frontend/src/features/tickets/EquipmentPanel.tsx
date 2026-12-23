import { useEffect, useState } from 'react';
import type { MaintidocApiClient } from '../../shared/api/client';
import type { EquipmentTickets } from '../../shared/api/types';
import { Loading, Notice, isAborted, toProblem, type Problem } from './Notice';

type Context = { equipmentId: string; records: string[]; tickets: EquipmentTickets['tickets'] };

interface Props {
  api: MaintidocApiClient;
  /** Equipment the user confirmed. It is never deduced from a photograph or an answer. */
  equipmentId: string;
  onConfirm: (equipmentId: string) => void;
  /** Equipment on which the user may create a ticket; null when creation is not available. */
  creatable: string[] | null;
  /** Changes when the data must be read again. */
  reloadKey: number;
}

export function EquipmentPanel({ api, equipmentId, onConfirm, creatable, reloadKey }: Props) {
  const [input, setInput] = useState(equipmentId);
  const [context, setContext] = useState<Context | null>(null);
  const [problem, setProblem] = useState<Problem | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setInput(equipmentId);
    if (!equipmentId) return;
    let cancelled = false;
    setLoading(true);
    setProblem(null);
    setContext((previous) => (previous?.equipmentId === equipmentId ? previous : null));
    Promise.all([api.getEquipmentHistory(equipmentId), api.getEquipmentTickets(equipmentId)])
      .then(([history, open]) => {
        if (!cancelled) setContext({ equipmentId, records: history.records, tickets: open.tickets });
      })
      .catch((error: unknown) => {
        if (cancelled || isAborted(error)) return;
        setContext(null);
        setProblem(toProblem(error));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [api, equipmentId, reloadKey]);

  return (
    <section className="panel" aria-labelledby="equipment-heading" data-testid="equipment-panel">
      <h2 id="equipment-heading">Équipement et maintenance</h2>
      <form
        className="maintenance-form"
        onSubmit={(event) => {
          event.preventDefault();
          if (input.trim()) onConfirm(input.trim());
        }}
      >
        <label htmlFor="equipment-id">Identifiant d’équipement</label>
        <input
          id="equipment-id"
          list="equipment-options"
          maxLength={100}
          value={input}
          onChange={(event) => setInput(event.target.value)}
          placeholder="Identifiant autorisé"
        />
        <datalist id="equipment-options">
          {creatable?.map((id) => <option key={id} value={id} />)}
        </datalist>
        <div className="composer-actions">
          <button type="submit" className="button-secondary" disabled={loading || !input.trim()}>
            Confirmer et consulter
          </button>
        </div>
      </form>

      {loading && <Loading>Lecture de l’historique et des tickets ouverts…</Loading>}
      {problem && <Notice problem={problem} />}

      {context && (
        <div data-testid="equipment-context">
          <p>
            Équipement confirmé : <strong>{context.equipmentId}</strong>
          </p>
          {context.tickets.length > 0 && (
            <p className="notice notice-warn" role="status">
              {context.tickets.length === 1 ? 'Un ticket est déjà ouvert' : `${context.tickets.length} tickets sont déjà ouverts`}{' '}
              sur cet équipement. Vérifiez qu’il ne s’agit pas du même problème avant d’en créer un autre.
            </p>
          )}
          <h3>Tickets ouverts</h3>
          {context.tickets.length === 0 && <p>Aucun ticket ouvert.</p>}
          <ul className="ticket-list">
            {context.tickets.map((ticket) => (
              <li key={ticket.ticket_id}>
                <strong>{ticket.ticket_id}</strong> — {ticket.title}{' '}
                <span className="badge badge-warn">{ticket.status === 'open' ? 'Ouvert' : 'En cours'}</span>
              </li>
            ))}
          </ul>
          <h3>Historique de maintenance</h3>
          {context.records.length === 0 && <p>Aucune intervention enregistrée.</p>}
          <ol className="timeline">
            {context.records.map((record, index) => (
              <li key={index}>{record}</li>
            ))}
          </ol>
        </div>
      )}

      <p className="note">
        Service de démonstration, données fictives. Aucun pilotage ni diagnostic garanti.{' '}
        {creatable?.length
          ? 'Un ticket est créé uniquement après votre approbation explicite, depuis une réponse vérifiée.'
          : 'Création de ticket indisponible dans cet espace.'}
      </p>
    </section>
  );
}
