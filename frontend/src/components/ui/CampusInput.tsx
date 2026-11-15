import React, { useEffect, useId, useRef, useState } from 'react';
import { X } from 'lucide-react';
import { searchCampuses, type CampusSuggestion } from '../../services/api';

// Rule Screening Bagian 4: master daftar kampus hanya dipakai untuk saran isian.
// Teks bebas tetap diizinkan bila kampus tidak ada di daftar.

interface CampusInputProps {
  id?: string;
  value: string;
  onChange: (value: string) => void;
  onPick?: (campus: CampusSuggestion) => void;
  placeholder?: string;
  className?: string;
  clearOnPick?: boolean;
}

export const CampusInput: React.FC<CampusInputProps> = ({
  id,
  value,
  onChange,
  onPick,
  placeholder,
  className = '',
  clearOnPick = false,
}) => {
  const listId = useId();
  const [items, setItems] = useState<CampusSuggestion[]>([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const latest = useRef(0);

  useEffect(() => {
    const q = value.trim();
    const request = ++latest.current;
    const timer = window.setTimeout(async () => {
      const results = q.length >= 2 ? await searchCampuses(q).catch(() => []) : [];
      if (request === latest.current) {
        setItems(results);
        setActive(-1);
      }
    }, 200);
    return () => window.clearTimeout(timer);
  }, [value]);

  const pick = (campus: CampusSuggestion) => {
    onChange(clearOnPick ? '' : campus.name);
    onPick?.(campus);
    setOpen(false);
    setItems([]);
  };

  const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (!open || items.length === 0) return;
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setActive((i) => (i + 1) % items.length);
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setActive((i) => (i <= 0 ? items.length - 1 : i - 1));
    } else if (e.key === 'Enter' && active >= 0) {
      e.preventDefault();
      pick(items[active]);
    } else if (e.key === 'Escape') {
      setOpen(false);
    }
  };

  const showList = open && items.length > 0;

  return (
    <div className="relative">
      <input
        id={id}
        type="text"
        role="combobox"
        aria-expanded={showList}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-activedescendant={active >= 0 ? `${listId}-${active}` : undefined}
        autoComplete="off"
        value={value}
        placeholder={placeholder}
        onChange={(e) => {
          onChange(e.target.value);
          setOpen(true);
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => window.setTimeout(() => setOpen(false), 120)}
        onKeyDown={onKeyDown}
        className={className}
      />
      {showList && (
        <ul
          id={listId}
          role="listbox"
          className="absolute z-50 mt-1 w-full max-h-64 overflow-auto rounded-lg border border-[#D5DFD9] bg-[#FCFDFC] p-1 text-sm shadow-tactile-lg"
        >
          {items.map((c, i) => (
            <li
              key={c.id}
              id={`${listId}-${i}`}
              role="option"
              aria-selected={i === active}
              onMouseDown={(e) => {
                e.preventDefault();
                pick(c);
              }}
              onMouseEnter={() => setActive(i)}
              className={`px-3 py-2 rounded-md cursor-pointer ${i === active ? 'bg-[#EBF6EF]' : ''}`}
            >
              <span className="text-[#13221C]">{c.name}</span>
              {c.aliases.length > 0 && (
                <span className="ml-2 text-[11px] font-mono text-[#385145]">{c.aliases.join(', ')}</span>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};

interface CampusTagInputProps {
  label: string;
  tags: string[];
  onChange: (tags: string[]) => void;
}

/** Daftar nama kampus (untuk tier) dengan saran dari master daftar kampus. */
export const CampusTagInput: React.FC<CampusTagInputProps> = ({ label, tags, onChange }) => {
  const [text, setText] = useState('');
  const inputId = useId();
  const add = (name: string) => {
    const trimmed = name.trim();
    if (trimmed && !tags.some((t) => t.toLowerCase() === trimmed.toLowerCase())) onChange([...tags, trimmed]);
    setText('');
  };
  return (
    <div className="space-y-1.5">
      <label htmlFor={inputId} className="block text-xs font-semibold text-[#2D4439]">
        {label} <span className="font-normal text-[#385145]">({tags.length} kampus)</span>
      </label>
      {tags.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {tags.map((t, i) => (
            <span key={t} className="inline-flex items-center gap-1 px-2 py-1 rounded-md text-xs bg-[#EBF6EF] text-[#124B2E] border border-[#BBE5CD]">
              {t}
              <button type="button" aria-label={`Hapus ${t}`} onClick={() => onChange(tags.filter((_, j) => j !== i))}>
                <X className="w-3 h-3" />
              </button>
            </span>
          ))}
        </div>
      )}
      <div
        onKeyDown={(e) => {
          if (e.key === 'Enter' && text.trim()) {
            e.preventDefault();
            add(text);
          }
        }}
      >
        <CampusInput
          id={inputId}
          value={text}
          onChange={setText}
          onPick={(c) => add(c.name)}
          clearOnPick
          placeholder="Ketik nama atau singkatan kampus"
          className="w-full px-3 py-2 rounded-lg bg-[#FCFDFC] border border-[#D5DFD9] text-sm text-[#13221C] focus:border-[#1B4938] outline-none"
        />
      </div>
    </div>
  );
};
