import React from 'react';
import { useCountUp, useMounted } from '../../utils/motion';

export const CountUp: React.FC<{ value: number; className?: string }> = ({ value, className }) => {
  const shown = useCountUp(value);
  return <span className={className}>{shown}</span>;
};

interface ScoreRingProps {
  /** 0–100 */
  value: number;
  size: number;
  stroke: number;
  color: string;
  track?: string;
  label?: string;
  className?: string;
  children?: React.ReactNode;
}

/** Cincin yang terisi dari nol sampai nilai. Teks di tengah lewat children. */
export const ScoreRing: React.FC<ScoreRingProps> = ({
  value,
  size,
  stroke,
  color,
  track = '#E2E8F0',
  label,
  className = '',
  children,
}) => {
  const mounted = useMounted();
  const r = (size - stroke) / 2;
  const circumference = 2 * Math.PI * r;
  const clamped = Math.max(0, Math.min(100, value));
  const offset = mounted ? circumference * (1 - clamped / 100) : circumference;
  return (
    <span className={`relative inline-flex flex-shrink-0 ${className}`} style={{ width: size, height: size }}>
      <svg
        width={size}
        height={size}
        viewBox={`0 0 ${size} ${size}`}
        style={{ transform: 'rotate(-90deg)' }}
        role={label ? 'img' : undefined}
        aria-label={label}
        aria-hidden={label ? undefined : true}
      >
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={track} strokeWidth={stroke} />
        <circle
          className="ring-arc"
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
        />
      </svg>
      {children && (
        <span aria-hidden="true" className="absolute inset-0 flex flex-col items-center justify-center">
          {children}
        </span>
      )}
    </span>
  );
};

/** Batang horizontal yang terisi dari nol. */
export const FillBar: React.FC<{ value: number; color: string; delayMs?: number; className?: string }> = ({
  value,
  color,
  delayMs = 0,
  className = 'h-2.5',
}) => {
  const mounted = useMounted();
  return (
    <div className={`rounded-full bg-slate-100 overflow-hidden ${className}`}>
      <div
        className="bar-fill h-full rounded-full"
        style={{
          width: `${mounted ? Math.max(0, Math.min(100, value)) : 0}%`,
          background: color,
          transitionDelay: `${delayMs}ms`,
        }}
      />
    </div>
  );
};
