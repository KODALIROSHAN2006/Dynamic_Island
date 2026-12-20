import React from 'react';
import {
  Activity,
  Check,
  ClipboardList,
  CloudSun,
  Cpu,
  GraduationCap,
  Hourglass,
  Layers,
  Maximize2,
  Monitor,
  Moon,
  Music,
  Paintbrush,
  QrCode,
  SlidersHorizontal,
  Sparkles,
  Sun,
} from 'lucide-react';
import {ACCENTS, contrastInk} from '../../data/defaults';
import type {
  AiStatus,
  IslandSettings,
  IslandView,
  OperatingMode,
  ThemeMode,
} from '../../types/island';
import {
  AppleToggle,
  CapsuleSlider,
  IOSGroupCard,
  IslandHeader,
  MenuRow,
} from '../IslandPrimitives';

const ToggleRow: React.FC<{
  icon: React.ReactNode;
  iconBg: string;
  label: string;
  checked: boolean;
  onChange: () => void;
  accent: string;
  divider?: boolean;
}> = ({icon, iconBg, label, checked, onChange, accent, divider = false}) => (
  <div
    className={`px-2.5 py-2 flex items-center justify-between gap-2.5 ${
      divider ? 'border-b border-[var(--island-hairline)]' : ''
    }`}
  >
    <div className="flex items-center gap-2.5 min-w-0">
      <span
        className="w-7 h-7 rounded-[8px] flex items-center justify-center shrink-0 text-white shadow-[inset_0_1px_0_rgba(255,255,255,0.22)]"
        style={{backgroundColor: iconBg}}
      >
        {icon}
      </span>
      <span className="text-[13.5px] font-medium text-[var(--island-text-primary)] truncate">
        {label}
      </span>
    </div>
    <AppleToggle checked={checked} onChange={onChange} accent={accent} label={label} />
  </div>
);

export const MainMenuScreen: React.FC<{
  onNavigate: (view: IslandView) => void;
  cpuPercent: number;
  openTodos: number;
  accent: string;
}> = ({
  onNavigate,
  cpuPercent,
  openTodos,
  accent,
}) => {
  const rows: Array<{
    view: IslandView;
    label: string;
    icon: React.ReactNode;
    iconBg: string;
    value?: string;
  }> = [
    {
      view: 'StudyHub',
      label: 'Study Hub',
      icon: <GraduationCap className="w-4 h-4" />,
      iconBg: '#FF9500',
      value: openTodos ? `${openTodos} open` : undefined,
    },
    {
      view: 'AiSearch',
      label: 'AI Assistant',
      icon: <Sparkles className="w-4 h-4" />,
      iconBg: '#5E5CE6',
    },
    {
      view: 'TimerSet',
      label: 'Timer & Pomodoro',
      icon: <Hourglass className="w-4 h-4" />,
      iconBg: '#FF9F0A',
    },
    {
      view: 'Clipboard',
      label: 'Clipboard History',
      icon: <ClipboardList className="w-4 h-4" />,
      iconBg: '#32ADE6',
    },
    {
      view: 'Weather',
      label: 'Weather',
      icon: <CloudSun className="w-4 h-4" />,
      iconBg: '#007AFF',
    },
    {
      view: 'Resources',
      label: 'System Monitor',
      icon: <Cpu className="w-4 h-4" />,
      iconBg: '#5856D6',
      value: `${Math.round(cpuPercent)}%`,
    },
    {
      view: 'Qr',
      label: 'Screen QR Code',
      icon: <QrCode className="w-4 h-4" />,
      iconBg: '#5E5CE6',
    },
    {
      view: 'Settings',
      label: 'Settings',
      icon: <SlidersHorizontal className="w-4 h-4" />,
      iconBg: '#636366',
    },
    {
      view: 'Look',
      label: 'Appearance',
      icon: <Paintbrush className="w-4 h-4" />,
      iconBg: '#BF5AF2',
    },
  ];

  return (
    <div className="w-full flex flex-col select-none" onClick={(e) => e.stopPropagation()}>
      <div className="px-4 pt-1.5 pb-0.5 flex items-center justify-center">
        <h2 className="text-[16px] font-semibold tracking-tight text-[var(--island-text-primary)]">
          Dynamic Island
        </h2>
      </div>
      <div className="px-2 pb-2 max-h-[386px] overflow-y-auto island-scroll flex flex-col gap-2">
        <IOSGroupCard>
          {rows.map((r, idx) => (
            <MenuRow
              key={r.view}
              icon={r.icon}
              iconBg={r.iconBg}
              label={r.label}
              value={r.value}
              accent={accent}
              divider={idx < rows.length - 1}
              onClick={() => onNavigate(r.view)}
            />
          ))}
        </IOSGroupCard>
      </div>
    </div>
  );
};

export const LookScreen: React.FC<{
  settings: IslandSettings;
  onUpdate: (patch: Partial<IslandSettings>) => void;
  onBack: () => void;
  accent: string;
  isDark: boolean;
}> = ({settings, onUpdate, onBack, accent, isDark}) => (
  <div className="w-full flex flex-col select-none" onClick={(e) => e.stopPropagation()}>
    <IslandHeader title="Appearance" onBack={onBack} accent={accent} />
    <div className="px-3 pb-3.5 flex flex-col gap-2.5 max-h-[380px] overflow-y-auto island-scroll">
      {/* Theme Mode iOS Segmented Control */}
      <IOSGroupCard className="p-2.5 flex items-center justify-between gap-2">
        <span className="text-[13px] font-medium text-[var(--island-text-primary)]">Theme</span>
        <div className="flex items-center gap-0.5 p-0.5 rounded-[10px] bg-[var(--island-control)]">
          {(['Auto', 'Light', 'Dark'] as ThemeMode[]).map((mode) => {
            const active = settings.themeMode === mode;
            return (
              <button
                key={mode}
                type="button"
                onClick={() => onUpdate({themeMode: mode})}
                className="px-2.5 py-1 rounded-[8px] text-[11.5px] font-semibold transition-all"
                style={{
                  backgroundColor: active ? accent : 'transparent',
                  color: active ? contrastInk(accent) : 'var(--island-text-secondary)',
                }}
              >
                {mode}
              </button>
            );
          })}
        </div>
      </IOSGroupCard>

      {/* Island Size & Top Gap Sliders */}
      <IOSGroupCard className="px-3 py-2 flex flex-col gap-2">
        <div className="flex items-center gap-3">
          <span className="text-[13px] font-medium text-[var(--island-text-primary)] w-22 shrink-0">
            Island size
          </span>
          <CapsuleSlider
            value={settings.scale}
            min={85}
            max={130}
            onChange={(v) => onUpdate({scale: v})}
            accent={accent}
            ariaLabel="Island size"
            className="flex-1"
          />
          <span className="tabular-display text-[12px] font-medium text-[var(--island-text-secondary)] w-11 text-right">
            {settings.scale}%
          </span>
        </div>

        <div className="h-px bg-[var(--island-hairline)]" />

        <div className="flex items-center gap-3">
          <span className="text-[13px] font-medium text-[var(--island-text-primary)] w-22 shrink-0">
            Top gap
          </span>
          <CapsuleSlider
            value={settings.gap}
            min={0}
            max={24}
            onChange={(v) => onUpdate({gap: v})}
            accent={accent}
            ariaLabel="Top gap"
            className="flex-1"
          />
          <span className="tabular-display text-[12px] font-medium text-[var(--island-text-secondary)] w-11 text-right">
            {settings.gap} px
          </span>
        </div>
      </IOSGroupCard>

      {/* Equalizer, Progress, Background selectors */}
      <IOSGroupCard className="px-3 py-1 flex flex-col">
        <div className="py-2 flex items-center justify-between text-[13px] border-b border-[var(--island-hairline)]">
          <span className="font-medium text-[var(--island-text-primary)]">Equalizer</span>
          <button
            type="button"
            onClick={() => onUpdate({bars: settings.bars === 'Bars' ? 'Dots' : 'Bars'})}
            className="text-[12.5px] font-medium"
            style={{color: accent}}
          >
            {settings.bars}
          </button>
        </div>
        <div className="py-2 flex items-center justify-between text-[13px] border-b border-[var(--island-hairline)]">
          <span className="font-medium text-[var(--island-text-primary)]">Progress style</span>
          <button
            type="button"
            onClick={() =>
              onUpdate({
                seekMode: settings.seekMode === 'Lyrics' ? 'Continuous' : 'Lyrics',
              })
            }
            className="text-[12.5px] font-medium"
            style={{color: accent}}
          >
            {settings.seekMode} · {settings.seekHover}
          </button>
        </div>
        <div className="py-2 flex items-center justify-between text-[13px]">
          <span className="font-medium text-[var(--island-text-primary)]">Player background</span>
          <button
            type="button"
            onClick={() => {
              const order: IslandSettings['background'][] = [
                'Nebula Haze',
                'Falling Stars',
                'Rising Embers',
              ];
              const next = order[(order.indexOf(settings.background) + 1) % order.length];
              onUpdate({background: next});
            }}
            className="text-[12.5px] font-medium"
            style={{color: accent}}
          >
            {settings.background}
          </button>
        </div>
      </IOSGroupCard>

      {/* Accent Swatches */}
      <IOSGroupCard className="p-2.5">
        <div className="flex items-center justify-between text-[12px] mb-2">
          <span className="font-medium text-[var(--island-text-secondary)]">Accent color</span>
          <span className="font-semibold text-[var(--island-text-primary)]">{settings.accent}</span>
        </div>
        <div className="flex items-center justify-between gap-1">
          {ACCENTS.map((sw) => {
            const hex = isDark ? sw.darkHex : sw.lightHex;
            const selected = settings.accent === sw.name;
            return (
              <button
                key={sw.name}
                type="button"
                aria-label={sw.name}
                onClick={() => onUpdate({accent: sw.name})}
                className="w-6 h-6 rounded-full border border-[var(--island-hairline)] flex items-center justify-center transition-transform active:scale-90"
                style={{
                  background:
                    sw.name === 'Album Art'
                      ? 'conic-gradient(#0A84FF, #30D158, #FFD60A, #FF453A, #BF5AF2, #0A84FF)'
                      : hex,
                }}
              >
                {selected && (
                  <span
                    className="w-2.5 h-2.5 rounded-full"
                    style={{backgroundColor: contrastInk(hex)}}
                  />
                )}
              </button>
            );
          })}
        </div>
      </IOSGroupCard>
    </div>
  </div>
);

export const SettingsScreen: React.FC<{
  settings: IslandSettings;
  aiStatus: AiStatus;
  onUpdate: (patch: Partial<IslandSettings>) => void;
  onNavigate: (view: IslandView) => void;
  onBack: () => void;
  accent: string;
}> = ({settings, aiStatus, onUpdate, onNavigate, onBack, accent}) => (
  <div className="w-full flex flex-col select-none" onClick={(e) => e.stopPropagation()}>
    <IslandHeader title="Settings" onBack={onBack} accent={accent} />
    <div className="px-3 pb-3 flex flex-col gap-2 max-h-[360px] overflow-y-auto island-scroll">
      <IOSGroupCard>
        <MenuRow
          icon={<Sparkles className="w-4 h-4" />}
          iconBg="#5856D6"
          label="AI Provider (Gemini)"
          value={aiStatus.available ? 'Connected' : 'Offline'}
          onClick={() => onNavigate('AiSettings')}
          divider
        />
        <ToggleRow
          icon={<Sparkles className="w-4 h-4" />}
          iconBg="#BF5AF2"
          label="Colored rim"
          checked={settings.rim}
          onChange={() => onUpdate({rim: !settings.rim})}
          accent={accent}
          divider
        />
        <ToggleRow
          icon={<Moon className="w-4 h-4 fill-current" />}
          iconBg="#5E5CE6"
          label="Do Not Disturb"
          checked={settings.dnd}
          onChange={() => onUpdate({dnd: !settings.dnd})}
          accent={accent}
          divider
        />
        <ToggleRow
          icon={<Maximize2 className="w-4 h-4" />}
          iconBg="#636366"
          label="Hide in fullscreen"
          checked={settings.fullscreenHide}
          onChange={() => onUpdate({fullscreenHide: !settings.fullscreenHide})}
          accent={accent}
          divider
        />
        <div className="px-2.5 py-2 flex items-center justify-between border-b border-[var(--island-hairline)]">
          <div className="flex items-center gap-2.5 text-[13.5px] font-medium">
            <span
              className="w-7 h-7 rounded-[8px] flex items-center justify-center shrink-0 text-white"
              style={{backgroundColor: '#FF9F0A'}}
            >
              <Music className="w-4 h-4" />
            </span>
            <span className="text-[var(--island-text-primary)]">Lyric transition</span>
          </div>
          <button
            type="button"
            onClick={() => {
              const order: IslandSettings['transition'][] = ['Smooth', 'Wave', 'Drum'];
              const next = order[(order.indexOf(settings.transition) + 1) % order.length];
              onUpdate({transition: next});
            }}
            className="text-[12.5px] font-semibold"
            style={{color: accent}}
          >
            {settings.transition}
          </button>
        </div>
      </IOSGroupCard>
    </div>
  </div>
);

export const AiSettingsScreen: React.FC<{
  aiStatus: AiStatus;
  onRefresh: () => void;
  onBack: () => void;
  accent: string;
}> = ({aiStatus, onRefresh, onBack, accent}) => (
  <div className="w-full flex flex-col select-none" onClick={(e) => e.stopPropagation()}>
    <IslandHeader
      title="Gemini AI"
      onBack={onBack}
      accent={accent}
      rightSlot={
        <button
          type="button"
          onClick={onRefresh}
          className="px-2.5 py-1 rounded-full bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] text-[11.5px] font-medium"
          style={{color: accent}}
        >
          Refresh
        </button>
      }
    />
    <div className="px-3 pb-3.5 flex flex-col gap-2">
      <IOSGroupCard className="p-3 flex flex-col gap-1.5">
        <div className="flex items-center justify-between">
          <span className="text-[13.5px] font-semibold text-[var(--island-text-primary)]">
            {aiStatus.available ? 'Gemini Connected' : 'Hosted AI Offline'}
          </span>
          <span
            className="text-[11.5px] font-semibold tabular-display"
            style={{
              color: aiStatus.available ? 'var(--island-toggle-on)' : 'var(--island-orange)',
            }}
          >
            {aiStatus.model}
          </span>
        </div>
        <p className="text-[12px] text-[var(--island-text-secondary)] leading-relaxed">
          {aiStatus.available
            ? 'The hosted Gemini backend is ready.'
            : aiStatus.reason || 'Hosted AI service is temporarily unreachable. Non-AI features remain available.'}
        </p>
      </IOSGroupCard>
      <IOSGroupCard className="px-3 py-2 text-[12px] text-[var(--island-text-secondary)] flex items-center justify-between">
        <span>Web Search grounding</span>
        <strong style={{color: accent}}>{aiStatus.webSearchSupported ? 'Automatic' : 'Unavailable'}</strong>
      </IOSGroupCard>
    </div>
  </div>
);
