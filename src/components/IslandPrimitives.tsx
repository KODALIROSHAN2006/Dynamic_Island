import React from 'react';
import {ChevronLeft, ChevronRight} from 'lucide-react';
import {contrastInk} from '../data/defaults';
import type {MediaTrack} from '../types/island';

interface IslandHeaderProps {
  title: string;
  onBack?: () => void;
  rightSlot?: React.ReactNode;
  accent?: string;
}

export const IslandHeader: React.FC<IslandHeaderProps> = ({
  title,
  onBack,
  rightSlot,
  accent = '#0A84FF',
}) => (
  <div className="flex items-center justify-between gap-2 px-3.5 pt-2.5 pb-1.5 shrink-0">
    <div className="flex items-center gap-2 min-w-0">
      {onBack && (
        <button
          type="button"
          onClick={onBack}
          aria-label="Back"
          className="w-7 h-7 rounded-full flex items-center justify-center bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] transition-transform active:scale-95 shrink-0"
          style={{color: accent}}
        >
          <ChevronLeft className="w-4 h-4 stroke-[2.25]" />
        </button>
      )}
      <h2 className="text-[15.5px] font-semibold tracking-tight text-[var(--island-text-primary)] truncate">
        {title}
      </h2>
    </div>
    {rightSlot && <div className="flex items-center gap-1.5 shrink-0">{rightSlot}</div>}
  </div>
);

interface AppleToggleProps {
  checked: boolean;
  onChange: () => void;
  accent?: string;
  label?: string;
}

export const AppleToggle: React.FC<AppleToggleProps> = ({checked, onChange, label}) => (
  <button
    type="button"
    role="switch"
    aria-checked={checked}
    aria-label={label}
    onClick={onChange}
    className="relative w-[46px] h-[26px] rounded-full transition-colors duration-200 shrink-0 focus-visible:outline-2 focus-visible:outline-offset-2"
    style={{
      backgroundColor: checked ? 'var(--island-toggle-on)' : 'var(--island-track)',
    }}
  >
    <span
      className={`absolute top-[2px] left-[2px] w-[22px] h-[22px] rounded-full bg-white shadow-[0_1px_3px_rgba(0,0,0,0.28)] transition-transform duration-200 ease-[cubic-bezier(0.32,0.72,0,1)] ${
        checked ? 'translate-x-5' : 'translate-x-0'
      }`}
    />
  </button>
);

interface CapsuleSliderProps {
  value: number;
  min?: number;
  max?: number;
  onChange: (value: number) => void;
  accent: string;
  ariaLabel: string;
  className?: string;
}

export const CapsuleSlider: React.FC<CapsuleSliderProps> = ({
  value,
  min = 0,
  max = 100,
  onChange,
  accent,
  ariaLabel,
  className = '',
}) => {
  const pct = Math.max(0, Math.min(100, ((value - min) / Math.max(1, max - min)) * 100));
  return (
    <div className={`relative flex items-center h-6 select-none group ${className}`}>
      <div className="w-full h-[5px] rounded-full bg-[var(--island-track)] overflow-hidden">
        <div
          className="h-full rounded-full transition-[width] duration-75"
          style={{width: `${pct}%`, backgroundColor: accent}}
        />
      </div>
      <div
        className="absolute w-3.5 h-3.5 rounded-full bg-white shadow-[0_1px_4px_rgba(0,0,0,0.3)] pointer-events-none -translate-x-1/2 border border-black/10 transition-transform group-hover:scale-110"
        style={{left: `${pct}%`}}
      />
      <input
        type="range"
        aria-label={ariaLabel}
        min={min}
        max={max}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
      />
    </div>
  );
};

interface MenuRowProps {
  icon: React.ReactNode;
  iconBg?: string;
  label: string;
  value?: string;
  danger?: boolean;
  onClick: () => void;
  accent?: string;
  active?: boolean;
  divider?: boolean;
}

export const MenuRow: React.FC<MenuRowProps> = ({
  icon,
  iconBg,
  label,
  value,
  danger,
  onClick,
  accent,
  active,
  divider = false,
}) => {
  const hasColoredBadge = Boolean(iconBg) && !danger;
  const badgeColor = danger
    ? 'rgba(255, 69, 58, 0.14)'
    : active && accent
      ? accent
      : hasColoredBadge
        ? iconBg
        : 'var(--island-control)';
  const glyphColor = danger
    ? 'var(--island-red)'
    : active && accent
      ? contrastInk(accent)
      : hasColoredBadge
        ? '#FFFFFF'
        : 'var(--island-text-secondary)';

  return (
    <button
      type="button"
      onClick={onClick}
      className={`w-full flex items-center justify-between gap-2.5 px-2.5 py-2 rounded-xl hover:bg-[var(--island-control)] active:scale-[0.99] transition-all text-left group ${
        divider ? 'border-b border-[var(--island-hairline)] rounded-none first:rounded-t-xl last:rounded-b-xl last:border-b-0' : ''
      }`}
    >
      <div className="flex items-center gap-2.5 min-w-0">
        <span
          className="w-7 h-7 rounded-[8px] flex items-center justify-center shrink-0 shadow-[inset_0_1px_0_rgba(255,255,255,0.22)]"
          style={{
            backgroundColor: badgeColor,
            color: glyphColor,
          }}
        >
          {icon}
        </span>
        <span
          className={`text-[13.5px] font-medium truncate ${
            danger ? 'text-[var(--island-red)]' : 'text-[var(--island-text-primary)]'
          }`}
        >
          {label}
        </span>
      </div>
      <div className="flex items-center gap-1.5 shrink-0">
        {value && (
          <span className="text-[12.5px] text-[var(--island-text-secondary)] tabular-display truncate max-w-[110px]">
            {value}
          </span>
        )}
        {!danger && <ChevronRight className="w-3.5 h-3.5 text-[var(--island-text-tertiary)] opacity-75" />}
      </div>
    </button>
  );
};

export const IOSGroupCard: React.FC<{children: React.ReactNode; className?: string}> = ({
  children,
  className = '',
}) => (
  <div
    className={`rounded-2xl bg-[var(--island-card)] border border-[var(--island-hairline)] overflow-hidden ${className}`}
  >
    {children}
  </div>
);

export const AlbumArtThumb: React.FC<{track: MediaTrack; sizeClass?: string; roundedClass?: string}> = ({
  track,
  sizeClass = 'w-16 h-16',
  roundedClass = 'rounded-xl',
}) => {
  const gradient =
    track.artVariant === 'night'
      ? 'from-[#38BDF8] via-[#0A84FF] to-[#081C3A]'
      : track.artVariant === 'dawn'
        ? 'from-[#6EE7B7] via-[#10B981] to-[#064E3B]'
        : 'from-[#F0ABFC] via-[#A855F7] to-[#2E1065]';

  return (
    <div
      className={`${sizeClass} ${roundedClass} bg-gradient-to-br ${gradient} relative overflow-hidden shrink-0 shadow-[0_6px_16px_rgba(0,0,0,0.28)] ring-1 ring-white/25`}
      aria-label={`${track.title} artwork`}
    >
      <div className="absolute -top-3 -left-3 w-12 h-12 rounded-full bg-white/30 blur-md" />
      <div className="absolute inset-0 bg-gradient-to-t from-black/25 via-transparent to-white/10" />
      <div className="absolute bottom-2 inset-x-2 h-px bg-white/25" />
      <div className="absolute bottom-3.5 inset-x-3 h-px bg-white/20" />
    </div>
  );
};
