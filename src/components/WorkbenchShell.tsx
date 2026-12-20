import React from 'react';
import {
  Bell,
  Bluetooth,
  Laptop,
  Moon,
  Play,
  SkipForward,
  Sun,
  Timer,
  Volume2,
} from 'lucide-react';
import {ACCENTS, contrastInk} from '../data/defaults';
import type {
  IslandSettings,
  IslandView,
  OperatingMode,
  StudyTab,
  ThemeMode,
} from '../types/island';
import {CapsuleSlider} from './IslandPrimitives';

interface WorkbenchShellProps {
  view: IslandView;
  settings: IslandSettings;
  isDark: boolean;
  accent: string;
  playing: boolean;
  onSelectView: (view: IslandView, studyTab?: StudyTab) => void;
  onExpandOrCollapse: () => void;
  onUpdateSettings: (patch: Partial<IslandSettings>) => void;
  onTriggerHeadset: () => void;
  onTriggerSampleNotification: () => void;
  onTriggerVolumeHud: () => void;
  onTriggerBrightnessHud: () => void;
  onTogglePlay: () => void;
  onNextTrack: () => void;
  onStartPomodoro25: () => void;
}

const VIEW_STATES: Array<{label: string; view: IslandView; studyTab?: StudyTab}> = [
  {label: 'Idle Pill', view: 'Idle'},
  {label: 'Idle Expanded', view: 'IdleBig'},
  {label: 'Media Pill', view: 'Media'},
  {label: 'Media Expanded', view: 'MediaBig'},
  {label: 'Study Hub', view: 'StudyHub', studyTab: 'todo'},
  {label: 'AI Assistant', view: 'AiSearch'},
  {label: 'Timer & Pomodoro', view: 'TimerSet'},
  {label: 'Clipboard History', view: 'Clipboard'},
  {label: 'Weather', view: 'Weather'},
  {label: 'System Monitor', view: 'Resources'},
  {label: 'Quick Controls', view: 'Quick'},
  {label: 'Appearance', view: 'Look'},
  {label: 'Main Menu', view: 'Menu'},
];

const WorkbenchShellInner: React.FC<WorkbenchShellProps> = ({
  view,
  settings,
  isDark,
  accent,
  playing,
  onSelectView,
  onExpandOrCollapse,
  onUpdateSettings,
  onTriggerHeadset,
  onTriggerSampleNotification,
  onTriggerVolumeHud,
  onTriggerBrightnessHud,
  onTogglePlay,
  onNextTrack,
  onStartPomodoro25,
}) => {
  const isCompact = view === 'Idle' || view === 'Media' || view === 'Timer';

  return (
    <div className="w-full max-w-[660px] mx-auto px-3 pb-10 relative z-10">
      <div
        className="rounded-[28px] p-5 border flex flex-col gap-4 backdrop-blur-2xl transition-colors"
        style={{
          backgroundColor: 'var(--workbench-bg)',
          borderColor: 'var(--workbench-border)',
          boxShadow: 'var(--workbench-shadow)',
        }}
      >
        {/* Header Row */}
        <div className="flex flex-col gap-1">
          <div className="flex items-start justify-between gap-3 flex-wrap">
            <div>
              <h1 className="text-[19px] font-semibold tracking-tight text-[var(--island-text-primary)]">
                Windows Dynamic Island
              </h1>
              <p className="text-[12px] text-[var(--island-text-secondary)]">
                Left-click to expand · Right-click for Menu · Middle-click or 400 ms hold for Quick Controls · Drop files onto the pill
              </p>
            </div>
          </div>

          <div className="pt-2.5 flex flex-wrap items-center justify-between gap-2">
            {/* Theme + Mode iOS Segmented Controls */}
            <div className="flex flex-wrap items-center gap-2">
              <div className="inline-flex items-center p-0.5 rounded-xl bg-[var(--island-control)] border border-[var(--island-hairline)]">
                {(['Auto', 'Light', 'Dark'] as ThemeMode[]).map((m) => {
                  const active = settings.themeMode === m;
                  return (
                    <button
                      key={m}
                      type="button"
                      onClick={() => onUpdateSettings({themeMode: m})}
                      className={`px-2.5 py-1 rounded-[9px] text-[11.5px] font-semibold flex items-center gap-1 transition-all ${
                        active
                          ? 'bg-[var(--island-card-solid)] text-[var(--island-text-primary)] shadow-sm'
                          : 'text-[var(--island-text-secondary)] hover:text-[var(--island-text-primary)]'
                      }`}
                    >
                      {m === 'Auto' ? (
                        <Laptop className="w-3 h-3" />
                      ) : m === 'Light' ? (
                        <Sun className="w-3 h-3" />
                      ) : (
                        <Moon className="w-3 h-3" />
                      )}
                      <span>{m}</span>
                    </button>
                  );
                })}
              </div>

              <div className="inline-flex items-center p-0.5 rounded-xl bg-[var(--island-control)] border border-[var(--island-hairline)]">
                {(['Normal', 'Game', 'Economy'] as OperatingMode[]).map((m) => {
                  const active = settings.mode === m;
                  return (
                    <button
                      key={m}
                      type="button"
                      onClick={() => onUpdateSettings({mode: m})}
                      className={`px-2.5 py-1 rounded-[9px] text-[11.5px] font-semibold transition-all ${
                        active
                          ? 'bg-[var(--island-card-solid)] text-[var(--island-text-primary)] shadow-sm'
                          : 'text-[var(--island-text-secondary)] hover:text-[var(--island-text-primary)]'
                      }`}
                    >
                      {m}
                    </button>
                  );
                })}
              </div>
            </div>

            <button
              type="button"
              onClick={onExpandOrCollapse}
              className="px-4 py-1.5 rounded-full text-[12.5px] font-semibold transition-transform active:scale-[0.98]"
              style={{backgroundColor: accent, color: contrastInk(accent)}}
            >
              {isCompact ? 'Expand Pill' : 'Collapse Pill'}
            </button>
          </div>
        </div>

        <div className="h-px bg-[var(--island-hairline)]" />

        {/* Container View State Grid */}
        <div className="flex flex-col gap-2">
          <div className="text-[12px] font-semibold text-[var(--island-text-secondary)]">
            Screens & Live Previews
          </div>
          <div className="flex flex-wrap gap-1.5">
            {VIEW_STATES.map((item) => {
              const active = view === item.view;
              return (
                <button
                  key={item.view}
                  type="button"
                  onClick={() => onSelectView(item.view, item.studyTab)}
                  className="px-2.5 py-1.5 rounded-xl text-[11.5px] font-medium border transition-all"
                  style={{
                    backgroundColor: active ? accent : 'var(--island-control)',
                    borderColor: active ? accent : 'var(--island-hairline)',
                    color: active ? contrastInk(accent) : 'var(--island-text-primary)',
                  }}
                >
                  {item.label}
                </button>
              );
            })}
          </div>
        </div>

        {/* Accent */}
        <div className="flex flex-col gap-2">
          <div className="flex items-center justify-between">
            <span className="text-[12px] font-semibold text-[var(--island-text-secondary)]">
              Accent Color
            </span>
            <span className="text-[11.5px] font-semibold text-[var(--island-text-primary)]">
              {settings.accent}
            </span>
          </div>
          <div className="flex items-center gap-1.5 flex-wrap">
            {ACCENTS.map((sw) => {
              const hex = isDark ? sw.darkHex : sw.lightHex;
              const selected = settings.accent === sw.name;
              return (
                <button
                  key={sw.name}
                  type="button"
                  aria-label={sw.name}
                  onClick={() => onUpdateSettings({accent: sw.name})}
                  className="w-6 h-6 rounded-full flex items-center justify-center transition-transform active:scale-90"
                  style={{
                    background:
                      sw.name === 'Album Art'
                        ? 'conic-gradient(#0A84FF, #30D158, #FFD60A, #FF453A, #BF5AF2, #0A84FF)'
                        : hex,
                    boxShadow: selected
                      ? `0 0 0 2px var(--island-card-solid), 0 0 0 4px ${accent}`
                      : '0 0 0 1px var(--island-hairline)',
                  }}
                />
              );
            })}
          </div>
        </div>

        {/* Scale & Top Gap Sliders */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="flex flex-col gap-1.5">
            <div className="flex items-center justify-between text-[12px]">
              <span className="font-medium text-[var(--island-text-secondary)]">Island Scale</span>
              <span className="tabular-display font-semibold text-[var(--island-text-primary)]">
                {settings.scale}%
              </span>
            </div>
            <CapsuleSlider
              value={settings.scale}
              min={85}
              max={130}
              onChange={(v) => onUpdateSettings({scale: v})}
              accent={accent}
              ariaLabel="Island Scale"
            />
          </div>

          <div className="flex flex-col gap-1.5">
            <div className="flex items-center justify-between text-[12px]">
              <span className="font-medium text-[var(--island-text-secondary)]">Top Gap</span>
              <span className="tabular-display font-semibold text-[var(--island-text-primary)]">
                {settings.gap} px
              </span>
            </div>
            <CapsuleSlider
              value={settings.gap}
              min={0}
              max={24}
              onChange={(v) => onUpdateSettings({gap: v})}
              accent={accent}
              ariaLabel="Top Gap"
            />
          </div>
        </div>

        <div className="h-px bg-[var(--island-hairline)]" />

        {/* System Event Triggers */}
        <div className="flex flex-col gap-2">
          <div className="text-[12px] font-semibold text-[var(--island-text-secondary)]">
            System Popups & Triggers
          </div>
          <div className="flex flex-wrap gap-1.5">
            <button
              type="button"
              onClick={onTriggerHeadset}
              className="px-2.5 py-1.5 rounded-xl bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] border border-[var(--island-hairline)] text-[11.5px] font-medium flex items-center gap-1.5"
            >
              <Bluetooth className="w-3.5 h-3.5" style={{color: accent}} />
              <span>Earbuds Popup</span>
            </button>
            <button
              type="button"
              onClick={onTriggerSampleNotification}
              className="px-2.5 py-1.5 rounded-xl bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] border border-[var(--island-hairline)] text-[11.5px] font-medium flex items-center gap-1.5"
            >
              <Bell className="w-3.5 h-3.5" style={{color: accent}} />
              <span>Test Notification</span>
            </button>
            <button
              type="button"
              onClick={onTriggerVolumeHud}
              className="px-2.5 py-1.5 rounded-xl bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] border border-[var(--island-hairline)] text-[11.5px] font-medium flex items-center gap-1.5"
            >
              <Volume2 className="w-3.5 h-3.5" style={{color: accent}} />
              <span>Volume HUD</span>
            </button>
            <button
              type="button"
              onClick={onTriggerBrightnessHud}
              className="px-2.5 py-1.5 rounded-xl bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] border border-[var(--island-hairline)] text-[11.5px] font-medium flex items-center gap-1.5"
            >
              <Sun className="w-3.5 h-3.5 text-[var(--island-orange)]" />
              <span>Brightness HUD</span>
            </button>
            <button
              type="button"
              onClick={onTogglePlay}
              className="px-2.5 py-1.5 rounded-xl bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] border border-[var(--island-hairline)] text-[11.5px] font-medium flex items-center gap-1.5"
            >
              <Play className="w-3.5 h-3.5" style={{color: accent}} />
              <span>{playing ? 'Pause Media' : 'Play Media'}</span>
            </button>
            <button
              type="button"
              onClick={onNextTrack}
              className="px-2.5 py-1.5 rounded-xl bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] border border-[var(--island-hairline)] text-[11.5px] font-medium flex items-center gap-1.5"
            >
              <SkipForward className="w-3.5 h-3.5" />
              <span>Next Track</span>
            </button>
            <button
              type="button"
              onClick={onStartPomodoro25}
              className="px-2.5 py-1.5 rounded-xl bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] border border-[var(--island-hairline)] text-[11.5px] font-medium flex items-center gap-1.5"
            >
              <Timer className="w-3.5 h-3.5 text-[var(--island-orange)]" />
              <span>Start 25m Focus</span>
            </button>
          </div>
        </div>

        {/* Honest Platform Capabilities Note */}
        <div className="rounded-2xl px-3.5 py-2.5 bg-[var(--island-control)] border border-[var(--island-hairline)] text-[11px] text-[var(--island-text-secondary)] leading-relaxed">
          <strong className="text-[var(--island-text-primary)]">Runtime Note:</strong> Live host CPU/RAM stats, hosted Gemini AI + Google Search, Open-Meteo weather, LRCLIB lyrics, Study Hub, and local `.ics` calendar import run directly here. Hardware OS hooks (WinRT GSMTC media, WMI/DDC brightness, Core Audio volume, and global screen QR capture) run in the synchronized Windows PySide6 desktop runtime (<code className="font-mono-num">main.py</code>).
        </div>
      </div>
    </div>
  );
};

export const WorkbenchShell = React.memo(WorkbenchShellInner);
