import React from 'react';
import {
  ClipboardList,
  GraduationCap,
  Menu,
  Moon,
  Pause,
  Play,
  SkipBack,
  SkipForward,
  Sparkles,
  Sun,
  Timer,
  Volume2,
  VolumeX,
} from 'lucide-react';
import type {IslandView, StudyTab} from '../../types/island';
import {CapsuleSlider} from '../IslandPrimitives';

interface QuickControlsScreenProps {
  playing: boolean;
  muted: boolean;
  dnd: boolean;
  brightness: number;
  volume: number;
  accent: string;
  onPrev: () => void;
  onTogglePlay: () => void;
  onNext: () => void;
  onToggleMute: () => void;
  onToggleDnd: () => void;
  onOpenMenu: () => void;
  onBrightnessChange: (val: number) => void;
  onVolumeChange: (val: number) => void;
  onOpenView: (view: IslandView, tab?: StudyTab) => void;
}

export const QuickControlsScreen: React.FC<QuickControlsScreenProps> = ({
  playing,
  muted,
  dnd,
  brightness,
  volume,
  accent,
  onPrev,
  onTogglePlay,
  onNext,
  onToggleMute,
  onToggleDnd,
  onOpenMenu,
  onBrightnessChange,
  onVolumeChange,
  onOpenView,
}) => {
  const tiles = [
    {
      key: 'prev',
      label: 'Previous',
      icon: <SkipBack className="w-3.5 h-3.5 fill-current" />,
      onClick: onPrev,
      active: false,
      activeColor: accent,
      danger: false,
    },
    {
      key: 'play',
      label: playing ? 'Pause' : 'Play',
      icon: playing ? (
        <Pause className="w-3.5 h-3.5 fill-current" />
      ) : (
        <Play className="w-3.5 h-3.5 fill-current" />
      ),
      onClick: onTogglePlay,
      active: false,
      activeColor: accent,
      danger: false,
    },
    {
      key: 'next',
      label: 'Next',
      icon: <SkipForward className="w-3.5 h-3.5 fill-current" />,
      onClick: onNext,
      active: false,
      activeColor: accent,
      danger: false,
    },
    {
      key: 'mute',
      label: muted ? 'Muted' : 'Audio',
      icon: muted ? <VolumeX className="w-3.5 h-3.5" /> : <Volume2 className="w-3.5 h-3.5" />,
      onClick: onToggleMute,
      active: false,
      activeColor: accent,
      danger: muted,
    },
    {
      key: 'dnd',
      label: dnd ? 'Focus On' : 'Focus',
      icon: <Moon className="w-3.5 h-3.5 fill-current" />,
      onClick: onToggleDnd,
      active: dnd,
      activeColor: 'var(--island-indigo)',
      danger: false,
    },
    {
      key: 'menu',
      label: 'All Apps',
      icon: <Menu className="w-3.5 h-3.5" />,
      onClick: onOpenMenu,
      active: false,
      activeColor: accent,
      danger: false,
    },
  ];

  const shortcuts: Array<{label: string; icon: React.ReactNode; onClick: () => void}> = [
    {
      label: 'Study Hub',
      icon: <GraduationCap className="w-3 h-3" />,
      onClick: () => onOpenView('StudyHub', 'todo'),
    },
    {
      label: 'Timer',
      icon: <Timer className="w-3 h-3" />,
      onClick: () => onOpenView('TimerSet'),
    },
    {
      label: 'Clipboard',
      icon: <ClipboardList className="w-3 h-3" />,
      onClick: () => onOpenView('Clipboard'),
    },
    {
      label: 'Gemini AI',
      icon: <Sparkles className="w-3 h-3" />,
      onClick: () => onOpenView('AiSearch'),
    },
  ];

  return (
    <div className="w-full p-2.5 flex flex-col gap-2 select-none" onClick={(e) => e.stopPropagation()}>
      <div className="grid grid-cols-3 gap-1.5">
        {tiles.map((t) => (
          <button
            key={t.key}
            type="button"
            onClick={t.onClick}
            className="h-9 px-2.5 rounded-2xl flex items-center justify-center gap-1.5 text-[12.5px] font-semibold transition-all active:scale-[0.97]"
            style={{
              backgroundColor: t.active
                ? t.activeColor
                : t.danger
                  ? 'rgba(255, 69, 58, 0.16)'
                  : 'var(--island-control)',
              color: t.active
                ? '#FFFFFF'
                : t.danger
                  ? 'var(--island-red)'
                  : 'var(--island-text-primary)',
            }}
          >
            {t.icon}
            <span className="truncate">{t.label}</span>
          </button>
        ))}
      </div>

      {/* Brightness & Volume Control Center Sliders */}
      <div className="px-2 py-1.5 rounded-2xl bg-[var(--island-control)] flex items-center justify-between gap-3">
        <div className="flex items-center gap-1.5 flex-1 min-w-0">
          <Sun className="w-3.5 h-3.5 text-[var(--island-orange)] shrink-0" />
          <CapsuleSlider
            value={brightness}
            min={20}
            max={100}
            onChange={onBrightnessChange}
            accent={accent}
            ariaLabel="Brightness"
            className="flex-1"
          />
          <span className="text-[11px] tabular-display font-medium text-[var(--island-text-secondary)] w-7 text-right">
            {brightness}%
          </span>
        </div>

        <div className="w-px h-4 bg-[var(--island-hairline)] shrink-0" />

        <div className="flex items-center gap-1.5 flex-1 min-w-0">
          {muted ? (
            <VolumeX className="w-3.5 h-3.5 text-[var(--island-red)] shrink-0" />
          ) : (
            <Volume2 className="w-3.5 h-3.5 text-[var(--island-text-primary)] shrink-0" />
          )}
          <CapsuleSlider
            value={volume}
            min={0}
            max={100}
            onChange={onVolumeChange}
            accent={accent}
            ariaLabel="Master Volume"
            className="flex-1"
          />
          <span className="text-[11px] tabular-display font-medium text-[var(--island-text-secondary)] w-7 text-right">
            {volume}%
          </span>
        </div>
      </div>

      {/* Quick Shortcuts Strip */}
      <div className="flex items-center gap-1.5">
        {shortcuts.map((sc) => (
          <button
            key={sc.label}
            type="button"
            onClick={sc.onClick}
            className="flex-1 py-1.5 px-1.5 rounded-xl bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] text-[11px] font-medium text-[var(--island-text-primary)] flex items-center justify-center gap-1 truncate transition-colors active:scale-[0.97]"
          >
            <span style={{color: accent}}>{sc.icon}</span>
            <span className="truncate">{sc.label}</span>
          </button>
        ))}
      </div>
    </div>
  );
};
