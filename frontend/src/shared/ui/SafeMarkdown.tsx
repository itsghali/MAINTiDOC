import { Fragment, type ReactNode } from 'react';

/**
 * Validates that a markdown link URL is strictly http: or https:.
 * Rejects javascript:, data:, vbscript:, file:, protocol-relative //, and control-char obfuscations.
 */
export function sanitizeLinkUrl(rawUrl: string): string | null {
  const cleaned = rawUrl.trim();
  if (!cleaned) return null;
  // Reject control characters or whitespace inside scheme (e.g. java\tscript:)
  if (/[\u0000-\u001F\u007F]/.test(cleaned)) return null;
  if (cleaned.startsWith('//')) return null;
  try {
    const parsed = new URL(cleaned);
    if (parsed.protocol === 'https:' || parsed.protocol === 'http:') {
      return parsed.href;
    }
    return null;
  } catch {
    return null;
  }
}

/**
 * Parses inline markdown tokens into pure React elements.
 * Raw HTML is NEVER parsed or injected (always rendered as escaped text nodes).
 */
function renderInline(text: string, keyPrefix: string): ReactNode[] {
  const nodes: ReactNode[] = [];
  // Matches: `code`, **bold**, *italic*, or [label](url) without nested brackets/parens (linear time, no ReDoS)
  const tokenRegex = /`([^`]+)`|\*\*([^*]+)\*\*|\*([^*]+)\*|\[([^\[\]]+)\]\(([^()\s]+)\)/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let tokenIndex = 0;

  while ((match = tokenRegex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      nodes.push(text.slice(lastIndex, match.index));
    }

    const key = `${keyPrefix}-${tokenIndex++}`;
    if (match[1] !== undefined) {
      nodes.push(<code key={key}>{match[1]}</code>);
    } else if (match[2] !== undefined) {
      nodes.push(<strong key={key}>{match[2]}</strong>);
    } else if (match[3] !== undefined) {
      nodes.push(<em key={key}>{match[3]}</em>);
    } else if (match[4] !== undefined && match[5] !== undefined) {
      const safeHref = sanitizeLinkUrl(match[5]);
      if (safeHref) {
        nodes.push(
          <a key={key} href={safeHref} target="_blank" rel="noopener noreferrer">
            {match[4]}
          </a>
        );
      } else {
        // Unsafe URL scheme: render label as harmless plain text.
        nodes.push(<Fragment key={key}>{match[4]}</Fragment>);
      }
    }

    lastIndex = tokenRegex.lastIndex;
  }

  if (lastIndex < text.length) {
    nodes.push(text.slice(lastIndex));
  }

  return nodes;
}

interface SafeMarkdownProps {
  content: string;
  className?: string;
  inline?: boolean;
}

/**
 * CSP-safe, XSS-safe markdown renderer using pure React elements (no dangerouslySetInnerHTML).
 * Supports paragraphs, unordered/ordered lists, blockquotes, bold, italic, inline code, and safe http(s) links.
 */
export function SafeMarkdown({ content, className, inline = false }: SafeMarkdownProps) {
  if (inline) {
    return <span className={className}>{renderInline(content, 'inline')}</span>;
  }

  const lines = content.replace(/\r\n/g, '\n').split('\n');
  const blocks: ReactNode[] = [];
  let i = 0;
  let blockIndex = 0;

  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) {
      i += 1;
      continue;
    }

    // Unordered list
    if (/^\s*[-*]\s+/.test(line)) {
      const items: ReactNode[] = [];
      let itemIdx = 0;
      while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) {
        const text = lines[i].replace(/^\s*[-*]\s+/, '');
        items.push(<li key={`ul-${blockIndex}-${itemIdx}`}>{renderInline(text, `ul-${blockIndex}-${itemIdx}`)}</li>);
        itemIdx += 1;
        i += 1;
      }
      blocks.push(<ul key={`blk-${blockIndex++}`}>{items}</ul>);
      continue;
    }

    // Ordered list
    if (/^\s*\d+\.\s+/.test(line)) {
      const items: ReactNode[] = [];
      let itemIdx = 0;
      while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
        const text = lines[i].replace(/^\s*\d+\.\s+/, '');
        items.push(<li key={`ol-${blockIndex}-${itemIdx}`}>{renderInline(text, `ol-${blockIndex}-${itemIdx}`)}</li>);
        itemIdx += 1;
        i += 1;
      }
      blocks.push(<ol key={`blk-${blockIndex++}`}>{items}</ol>);
      continue;
    }

    // Blockquote
    if (/^\s*>\s?/.test(line)) {
      const quoteLines: string[] = [];
      while (i < lines.length && /^\s*>\s?/.test(lines[i])) {
        quoteLines.push(lines[i].replace(/^\s*>\s?/, ''));
        i += 1;
      }
      blocks.push(
        <blockquote key={`blk-${blockIndex}`} className="safe-md-quote">
          {renderInline(quoteLines.join(' '), `bq-${blockIndex}`)}
        </blockquote>
      );
      blockIndex += 1;
      continue;
    }

    // Paragraph (join consecutive non-special lines)
    const paraLines: string[] = [];
    while (
      i < lines.length &&
      lines[i].trim() !== '' &&
      !/^\s*[-*]\s+/.test(lines[i]) &&
      !/^\s*\d+\.\s+/.test(lines[i]) &&
      !/^\s*>\s?/.test(lines[i])
    ) {
      paraLines.push(lines[i]);
      i += 1;
    }
    blocks.push(
      <p key={`blk-${blockIndex}`} className="safe-md-p">
        {renderInline(paraLines.join(' '), `p-${blockIndex}`)}
      </p>
    );
    blockIndex += 1;
  }

  return <div className={className ? `safe-md ${className}` : 'safe-md'}>{blocks}</div>;
}
