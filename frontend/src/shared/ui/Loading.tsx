import type { ReactNode } from 'react';

/** Indeterminate on purpose: the server reports no measurable percentage. */
export function Loading({ children }: { children: ReactNode }) {
  return (
    <p role="status" aria-live="polite" className="loading">
      <span className="spinner" aria-hidden="true" />
      <span>{children}</span>
    </p>
  );
}
