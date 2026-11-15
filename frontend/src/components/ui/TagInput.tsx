import React, { useState } from 'react';
import { X, Plus, Sparkles } from 'lucide-react';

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
}

export const TagInput: React.FC<TagInputProps> = ({
  id,
  label,
  tags,
  onChange,
  suggestions = [],
  placeholder = 'Ketik skill lalu tekan Enter...',
  className = '',
  hint,
  required = false,
  countNoun = 'skill',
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

  const removeTag = (index: number) => {
    onChange(tags.filter((_, idx) => idx !== index));
  };

  // Suggestions that aren't yet added
  const remainingSuggestions = suggestions.filter(
    (sug) => !tags.some((t) => t.toLowerCase() === sug.toLowerCase())
  );

  return (
    <div className={`space-y-2 ${className}`}>
      {label && (
        <div className="flex items-center justify-between">
          <label
            htmlFor={id}
            className="block text-xs font-semibold uppercase tracking-wider text-[#13221C]"
          >
            {label} {required && <span className="text-[#8C1819]">*</span>}
          </label>
          <span className="text-[11px] font-mono text-[#385145]">
            {tags.length} {countNoun} terdaftar
          </span>
        </div>
      )}

      {/* Main Tag Container */}
      <div className="min-h-[46px] p-1.5 rounded-lg border border-[#D5DFD9] bg-[#FCFDFC] hover:border-[#1B4938] focus-within:border-[#1B4938] focus-within:ring-2 focus-within:ring-[#1B4938]/15 transition-all flex flex-wrap items-center gap-1.5 shadow-tactile-sm">
        {tags.map((tag, idx) => (
          <span
            key={`${tag}-${idx}`}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-xs font-mono font-semibold bg-[#EBF6EF] text-[#124B2E] border border-[#BBE5CD] shadow-tactile-sm"
          >
            <span>{tag}</span>
            <button
              type="button"
              onClick={() => removeTag(idx)}
              className="text-[#1B6C47] hover:text-[#8C1819] p-0.5 rounded hover:bg-[#BBE5CD]/40 transition-colors"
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
          onBlur={() => inputValue && addTag(inputValue)}
          placeholder={tags.length === 0 ? placeholder : 'Tambah lagi...'}
          className="flex-1 min-w-[130px] bg-transparent text-sm text-[#13221C] placeholder-[#768F83] px-2 py-1 outline-none"
        />
      </div>

      {hint && <p className="text-xs text-[#385145]">{hint}</p>}

      {/* Quick Suggestions from Position Requirements */}
      {remainingSuggestions.length > 0 && (
        <div className="pt-1">
          <div className="flex items-center gap-1.5 text-[11px] font-semibold text-[#385145] mb-1.5">
            <Sparkles className="w-3 h-3 text-[#8A4C05]" />
            <span>Rekomendasi Kompetensi Lowongan (Klik untuk menambahkan):</span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {remainingSuggestions.slice(0, 8).map((sug) => (
              <button
                key={sug}
                type="button"
                onClick={() => addTag(sug)}
                className="inline-flex items-center gap-1 text-[11px] font-mono px-2 py-0.5 rounded bg-[#EBF1EE] hover:bg-[#D5DFD9] text-[#2D4439] hover:text-[#13221C] border border-[#D5DFD9] transition-colors shadow-tactile-sm"
              >
                <Plus className="w-2.5 h-2.5 text-[#1B4938]" />
                <span>{sug}</span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
