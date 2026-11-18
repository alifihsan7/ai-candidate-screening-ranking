import { useEffect, useRef, useState } from 'react';

const REDUCE_QUERY = '(prefers-reduced-motion: reduce)';

export function prefersReducedMotion(): boolean {
  return typeof window !== 'undefined' && !!window.matchMedia && window.matchMedia(REDUCE_QUERY).matches;
}

/** True satu frame setelah dipasang; dipakai agar transisi (cincin, batang) mulai dari nol. */
export function useMounted(): boolean {
  const [mounted, setMounted] = useState(prefersReducedMotion);
  useEffect(() => {
    if (mounted) return;
    const raf = requestAnimationFrame(() => requestAnimationFrame(() => setMounted(true)));
    return () => cancelAnimationFrame(raf);
  }, [mounted]);
  return mounted;
}

/** Angka naik dari nol ke target. Langsung ke target bila gerakan dikurangi. */
export function useCountUp(target: number, duration = 1200): number {
  const reduce = prefersReducedMotion();
  const [value, setValue] = useState(0);
  const shown = useRef(0);
  useEffect(() => {
    if (reduce) return;
    let raf = 0;
    const from = shown.current;
    const start = performance.now();
    const step = (now: number) => {
      const p = Math.min(1, (now - start) / duration);
      const next = Math.round(from + (target - from) * (1 - Math.pow(1 - p, 3)));
      shown.current = next;
      setValue(next);
      if (p < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [target, duration, reduce]);
  return reduce ? target : value;
}
