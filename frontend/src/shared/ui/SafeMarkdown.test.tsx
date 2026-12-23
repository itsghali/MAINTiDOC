import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { SafeMarkdown, sanitizeLinkUrl } from './SafeMarkdown';

describe('SafeMarkdown & URL sanitization', () => {
  it('blocks javascript:, data:, vbscript:, control-char, and protocol-relative URLs', () => {
    expect(sanitizeLinkUrl('javascript:alert(1)')).toBeNull();
    expect(sanitizeLinkUrl('JAVASCRIPT:alert(1)')).toBeNull();
    expect(sanitizeLinkUrl('java\tscript:alert(1)')).toBeNull();
    expect(sanitizeLinkUrl('data:text/html,<script>alert(1)</script>')).toBeNull();
    expect(sanitizeLinkUrl('vbscript:msgbox(1)')).toBeNull();
    expect(sanitizeLinkUrl('//evil.example/payload')).toBeNull();
    expect(sanitizeLinkUrl('https://example.org/manual')).toBe('https://example.org/manual');
  });

  it('renders raw HTML tags strictly as harmless text without injecting elements', () => {
    const { container } = render(
      <SafeMarkdown content={'Texte <script>alert("xss")</script> et <img src=x onerror=alert(1)>'} />
    );
    expect(container.querySelector('script')).toBeNull();
    expect(container.querySelector('img')).toBeNull();
    expect(container.textContent).toContain('<script>alert("xss")</script>');
  });

  it('renders unsafe markdown links as plain text and safe https links with noopener noreferrer', () => {
    const { container } = render(
      <SafeMarkdown content={'[Malveillant](javascript:alert(1)) et [Manuel](https://docs.example.org/p1)'} />
    );
    const links = container.querySelectorAll('a');
    expect(links).toHaveLength(1);
    expect(links[0]).toHaveAttribute('href', 'https://docs.example.org/p1');
    expect(links[0]).toHaveAttribute('rel', 'noopener noreferrer');
    expect(screen.getByText(/Malveillant/)).toBeInTheDocument();
  });

  it('supports lists, blockquotes, bold, italic, and inline code', () => {
    const { container } = render(
      <SafeMarkdown content={'- **Étape 1** : couper `24V`\n- *Vérifier* le fusible\n> Note de sécurité'} />
    );
    expect(container.querySelector('ul')).not.toBeNull();
    expect(container.querySelector('strong')).toHaveTextContent('Étape 1');
    expect(container.querySelector('code')).toHaveTextContent('24V');
    expect(container.querySelector('em')).toHaveTextContent('Vérifier');
    expect(container.querySelector('blockquote')).toHaveTextContent('Note de sécurité');
  });

  it('handles pathological unclosed link input in linear time (ReDoS protection)', () => {
    const start = performance.now();
    const { container } = render(<SafeMarkdown content={'[a]('.repeat(20_000)} />);
    const elapsed = performance.now() - start;
    expect(elapsed).toBeLessThan(500);
    expect(container.querySelector('a')).toBeNull();
  });
});
