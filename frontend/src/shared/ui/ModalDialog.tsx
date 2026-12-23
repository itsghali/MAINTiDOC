import { useLayoutEffect, useRef, type KeyboardEvent, type ReactNode, type RefObject } from 'react';

interface ModalDialogProps {
  titleId: string;
  className?: string;
  disabled?: boolean;
  onClose: () => void;
  initialFocusRef?: RefObject<HTMLElement | null>;
  returnFocusRef?: RefObject<HTMLElement | null>;
  dialogRef?: RefObject<HTMLDialogElement | null>;
  children: ReactNode;
}

const FOCUSABLE_SELECTOR =
  'button:not(:disabled), a[href], input:not(:disabled), select:not(:disabled), textarea:not(:disabled), [tabindex="0"]';

/**
 * Accessible native <dialog> with focus trap, Escape handling, and focus restoration.
 */
export function ModalDialog({
  titleId,
  className,
  disabled = false,
  onClose,
  initialFocusRef,
  returnFocusRef,
  dialogRef: externalRef,
  children,
}: ModalDialogProps) {
  const internalRef = useRef<HTMLDialogElement | null>(null);
  const dialogRef = externalRef ?? internalRef;

  useLayoutEffect(() => {
    const dialog = dialogRef.current;
    const previouslyFocused = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    if (dialog && typeof dialog.showModal === 'function' && !dialog.open) {
      dialog.showModal();
    }
    if (initialFocusRef?.current) {
      initialFocusRef.current.focus();
    } else {
      dialog?.focus();
    }
    return () => {
      if (dialog && typeof dialog.close === 'function' && dialog.open) {
        dialog.close();
      }
      const target = returnFocusRef?.current ?? previouslyFocused;
      if (target && target.isConnected && !target.matches(':disabled')) {
        target.focus();
      }
    };
  }, [dialogRef, initialFocusRef, returnFocusRef]);

  const handleKeyDown = (event: KeyboardEvent<HTMLDialogElement>) => {
    if (event.key === 'Escape') {
      event.preventDefault();
      event.stopPropagation();
      if (!disabled) onClose();
      return;
    }
    if (event.key !== 'Tab') return;
    const focusable = [...event.currentTarget.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR)];
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    const active = document.activeElement;
    if (!first || !last) {
      event.preventDefault();
    } else if (event.shiftKey && (active === first || active === event.currentTarget)) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && active === last) {
      event.preventDefault();
      first.focus();
    }
  };

  return (
    <dialog
      ref={dialogRef}
      className={className}
      aria-labelledby={titleId}
      tabIndex={-1}
      onKeyDown={handleKeyDown}
      onCancel={(event) => {
        event.preventDefault();
        if (!disabled) onClose();
      }}
    >
      {children}
    </dialog>
  );
}
