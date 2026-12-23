import { useEffect, useRef } from 'react';
import { t } from '../../../shared/i18n';

interface ComposerFormProps {
  question: string;
  onQuestionChange: (text: string) => void;
  photoFile: File | null;
  onPhotoChange: (file: File | null) => void;
  submitting: boolean;
  disabled: boolean;
  onSubmit: (event: React.FormEvent) => void;
}

export function ComposerForm({
  question,
  onQuestionChange,
  photoFile,
  onPhotoChange,
  submitting,
  disabled,
  onSubmit,
}: ComposerFormProps) {
  const photoInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    if (!photoFile && photoInputRef.current) {
      photoInputRef.current.value = '';
    }
  }, [photoFile]);

  const handleClearPhoto = () => {
    onPhotoChange(null);
    if (photoInputRef.current) {
      photoInputRef.current.value = '';
    }
  };

  return (
    <form className="composer-form" onSubmit={onSubmit} data-testid="composer-form">
      <label htmlFor="turn-question">{t('assistant.question_label')}</label>
      <textarea
        id="turn-question"
        maxLength={2000}
        required
        value={question}
        onChange={(e) => onQuestionChange(e.target.value)}
        placeholder={t('assistant.question_placeholder')}
      />

      <label htmlFor="turn-photo">{t('assistant.photo_label')}</label>
      <input
        ref={photoInputRef}
        id="turn-photo"
        type="file"
        accept="image/jpeg,image/png,image/webp"
        onChange={(e) => onPhotoChange(e.target.files?.[0] ?? null)}
      />

      {photoFile && (
        <div className="photo-selected-bar" data-testid="photo-selected-bar">
          <span className="conversation-item-meta">
            {t('assistant.photo_selected', { name: photoFile.name })}
          </span>
          <button
            type="button"
            className="button-secondary touch-target"
            onClick={handleClearPhoto}
          >
            {t('assistant.photo_remove')}
          </button>
        </div>
      )}

      <div className="composer-actions">
        <button type="submit" className="touch-target" disabled={submitting || disabled}>
          {submitting ? t('assistant.submitting') : t('assistant.submit')}
        </button>
      </div>
    </form>
  );
}
