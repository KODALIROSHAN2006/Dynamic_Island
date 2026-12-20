import type {LrcLine} from '../types/island';

export function parseLrc(raw: string): LrcLine[] {
  if (!raw.trim()) return [];
  const offsetMatch = raw.match(/\[offset:\s*([+-]?\d+)\]/i);
  const shiftSec = offsetMatch ? Number(offsetMatch[1]) / 1000 : 0;
  const lines: LrcLine[] = [];

  for (const row of raw.split(/\r?\n/)) {
    const stamps = [...row.matchAll(/\[(\d+):(\d+(?:\.\d+)?)\]/g)];
    if (!stamps.length) continue;
    const last = stamps[stamps.length - 1];
    const textStart = (last.index ?? 0) + last[0].length;
    const text = row.slice(textStart).trim();
    for (const stamp of stamps) {
      const minutes = Number(stamp[1]);
      const seconds = Number(stamp[2]);
      const time = Math.max(0, minutes * 60 + seconds - shiftSec);
      lines.push({time, text});
    }
  }
  return lines.sort((a, b) => a.time - b.time);
}

export function formatDuration(seconds: number, full = false): string {
  const safe = Math.max(0, Math.ceil(seconds));
  const mins = Math.floor(safe / 60);
  const secs = safe % 60;
  if (mins >= 60) {
    const hrs = Math.floor(mins / 60);
    const remMins = mins % 60;
    return `${hrs}:${String(remMins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
  }
  return full
    ? `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
    : `${mins}:${String(secs).padStart(2, '0')}`;
}
