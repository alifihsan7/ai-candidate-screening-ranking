import React, { useState } from 'react';
import { X, Plus } from 'lucide-react';

/** Judul bagian yang dikenali saat menempel teks beberapa baris. */
export interface PasteHeading {
  /** Awalan yang ditambahkan ke tiap baris di bawah judul ini, misalnya "Nilai tambah: ". */
  prefix?: string;
  /** Baris di bawah judul ini dibuang (misalnya ringkasan yang bukan butir). */
  skip?: boolean;
}

interface TagInputProps {
  id?: string;
  label?: string;
  tags: string[];
  onChange: (tags: string[]) => void;
  suggestions?: string[];
  placeholder?: string;
  className?: string;
  hint?: string;
  required?: boolean;
  countNoun?: string;
  /** Judul (huruf kecil, tanpa titik dua) yang dikenali saat menempel; judulnya sendiri tidak jadi item. */
  pasteHeadings?: Record<string, PasteHeading>;
}

export const TagInput: React.FC<TagInputProps> = ({
  id,
  label,
  tags,
  onChange,
  suggestions = [],
  placeholder = 'Ketik keahlian lalu tekan Enter',
  className = '',
  hint,
  required = false,
  countNoun = 'skill',
  pasteHeadings,
}) => {
  const [inputValue, setInputValue] = useState('');

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' || e.key === ',') {
      e.preventDefault();
      addTag(inputValue);
    } else if (e.key === 'Backspace' && !inputValue && tags.length > 0) {
      removeTag(tags.length - 1);
    }
  };

  const addTag = (text: string) => {
    const trimmed = text.trim().replace(/^,+|,+$/g, '');
    if (!trimmed) return;
    if (!tags.some((t) => t.toLowerCase() === trimmed.toLowerCase())) {
      onChange([...tags, trimmed]);
    }
    setInputValue('');
  };

  // Teks beberapa baris yang ditempel: satu baris jadi satu item, tanda butir di awal baris dibuang
  const handlePaste = (e: React.ClipboardEvent<HTMLInputElement>) => {
    const pasted = e.clipboardData.getData('text');
    if (!/\r?\n/.test(pasted)) return;
    e.preventDefault();
    const lines: string[] = [];
    let current: PasteHeading = {};
    for (const raw of pasted.split(/\r?\n/)) {
      const line = raw.replace(/^\s*(?:[-*+•·▪◦●○➢>]|\d+[.)])\s*/, '').trim();
      if (!line) continue;
      const heading = pasteHeadings?.[line.replace(/\s*:\s*$/, '').toLowerCase()];
      if (heading) {
        current = heading;
        continue;
      }
      if (current.skip) continue;
      lines.push(`${current.prefix ?? ''}${line}`);
    }
    const next = [...tags];
    for (const line of lines) {
      if (!next.some((t) => t.toLowerCase() === line.toLowerCase())) next.push(line);
    }
    if (next.length !== tags.length) onChange(next);
    setInputValue('');
  };

  const removeTag = (index: number) => {
    onChange(tags.filter((_, idx) => idx !== index));
  };

  const remainingSuggestions = suggestions.filter(
    (sug) => !tags.some((t) => t.toLowerCase() === sug.toLowerCase())
  );

  return (
    <div className={`space-y-2 ${className}`}>
      {label && (
        <div className="flex items-center justify-between">
          <label
            htmlFor={id}
            className="field-label !mb-0"
          >
            {label} {required && <span className="text-[#B91C1C]">*</span>}
          </label>
          <span className="text-[13px] font-mono text-[#475569]">
            {tags.length} {countNoun} terdaftar
          </span>
        </div>
      )}

      <div className="min-h-[48px] p-2 rounded-xl border border-[#CBD5E1] bg-[#FFFFFF] hover:border-[#2563EB] focus-within:border-[#2563EB] focus-within:ring-4 focus-within:ring-[#2563EB]/15 transition-all flex flex-wrap items-center gap-2">
        {tags.map((tag, idx) => (
          <span
            key={`${tag}-${idx}`}
            className="pop inline-flex items-start gap-1 max-w-full pl-3.5 pr-1.5 py-1.5 rounded-xl text-sm leading-relaxed font-medium bg-[#2563EB] text-white text-left"
          >
            <span className="min-w-0 py-0.5 break-words">{tag}</span>
            <button
              type="button"
              onClick={() => removeTag(idx)}
              className="w-7 h-7 flex-shrink-0 flex items-center justify-center rounded-full text-white hover:bg-white/20 transition-colors"
              aria-label={`Hapus ${tag}`}
            >
              <X className="w-3 h-3" />
            </button>
          </span>
        ))}

        <input
          type="text"
          id={id}
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onKeyDown={handleKeyDown}
          onPaste={handlePaste}
          onBlur={() => inputValue && addTag(inputValue)}
          placeholder={tags.length === 0 ? placeholder : 'Tambah lagi'}
          className="flex-1 min-w-[130px] min-h-[34px] bg-transparent text-base text-[#0F172A] placeholder-[#64748B] px-2 py-1 outline-none"
        />
      </div>

      {hint && <p className="text-sm text-[#475569]">{hint}</p>}

      {remainingSuggestions.length > 0 && (
        <div className="pt-1">
          <div className="flex items-center gap-1.5 text-[13px] font-semibold text-[#475569] mb-1.5">
            <span>Kompetensi yang dicari lowongan ini (klik untuk menambahkan):</span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {remainingSuggestions.slice(0, 8).map((sug) => (
              <button
                key={sug}
                type="button"
                onClick={() => addTag(sug)}
                className="inline-flex items-center gap-1 text-[13px] px-3 min-h-[32px] rounded-full bg-[#F1F5F9] hover:bg-[#E2E8F0] text-[#334155] hover:text-[#0F172A] border border-[#E2E8F0] transition-colors shadow-tactile-sm"
              >
                <Plus className="w-2.5 h-2.5 text-[#2563EB]" />
                <span>{sug}</span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
