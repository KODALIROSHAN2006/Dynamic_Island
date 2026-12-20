import React, {useMemo} from 'react';
import {
  ArrowUp,
  Battery,
  BatteryCharging,
  Bluetooth,
  BluetoothOff,
  Cloud,
  CloudLightning,
  CloudRain,
  CloudSun,
  Mic,
  MicOff,
  Search,
  Snowflake,
  Sun,
} from 'lucide-react';
import type {
  AssignmentItem,
  CalendarEvent,
  ClipboardEntry,
  ExamItem,
  IslandSettings,
  IslandView,
  QuickNote,
  ReminderItem,
  StudyTab,
  TimetableEntry,
  TodoItem,
  WeatherForecast,
} from '../../types/island';
import {contrastInk} from '../../data/defaults';
import {runLocalSmartSearch, type SmartSearchHit} from '../../utils/smartSearch';

interface ClockScreenProps {
  compact: boolean;
  now: Date;
  settings: IslandSettings;
  forecast: WeatherForecast;
  headset: {name: string; battery: number; connected: boolean};
  laptopBattery: {charging: boolean; level: number};
  accent: string;
  isDark: boolean;
  playing: boolean;
  pillHovered: boolean;
  searchQuery: string;
  onSearchChange: (q: string) => void;
  onAskAi: (query: string) => void;
  onOpenView: (view: IslandView, studyTab?: StudyTab) => void;
  onQuickAction: (actionId: string) => void;
  voiceListening: boolean;
  onToggleVoice: () => void;
  studyContext: {
    todos: TodoItem[];
    notes: QuickNote[];
    exams: ExamItem[];
    assignments: AssignmentItem[];
    reminders: ReminderItem[];
    timetable: TimetableEntry[];
    events: CalendarEvent[];
    clipboard: ClipboardEntry[];
  };
  nextAgendaLabel: string;
}

export function renderWeatherIcon(code?: number, isDay = 1, className = 'w-5 h-5') {
  if (code === undefined) return <CloudSun className={`${className} text-[#FF9F0A]`} />;
  if (code === 0) return <Sun className={`${className} text-[#FF9F0A]`} />;
  if (code <= 3) return <CloudSun className={`${className} text-[#64D2FF]`} />;
  if (code <= 48) return <Cloud className={`${className} text-[#8E8E93]`} />;
  if (code <= 67 || (code >= 80 && code <= 82))
    return <CloudRain className={`${className} text-[#0A84FF]`} />;
  if (code <= 77 || (code >= 85 && code <= 86))
    return <Snowflake className={`${className} text-[#64D2FF]`} />;
  if (code >= 95) return <CloudLightning className={`${className} text-[#FFD60A]`} />;
  return isDay ? (
    <CloudSun className={`${className} text-[#FF9F0A]`} />
  ) : (
    <Cloud className={`${className} text-[#8E8E93]`} />
  );
}

export const ClockScreen: React.FC<ClockScreenProps> = ({
  compact,
  now,
  settings,
  forecast,
  headset,
  laptopBattery,
  accent,
  isDark,
  searchQuery,
  onSearchChange,
  onAskAi,
  onOpenView,
  onQuickAction,
  voiceListening,
  onToggleVoice,
  studyContext,
  nextAgendaLabel,
}) => {
  const hour24 = now.getHours();
  const hour12 = hour24 % 12 || 12;
  const mins = String(now.getMinutes()).padStart(2, '0');
  const suffix = hour24 >= 12 ? 'PM' : 'AM';
  const dateLabel = now.toLocaleDateString([], {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
  });

  const smartHits = useMemo<SmartSearchHit[]>(
    () => runLocalSmartSearch(searchQuery, studyContext),
    [searchQuery, studyContext],
  );

  if (compact) {
    return (
      <div className="w-full h-full px-3 flex items-center justify-center gap-2 select-none">
        <span className="tabular-display text-[15px] font-semibold tracking-tight text-[var(--island-text-primary)]">
          {hour12}:{mins}
          <span className="ml-1 text-[10.5px] font-medium text-[var(--island-text-secondary)]">
            {suffix}
          </span>
        </span>
      </div>
    );
  }

  const currentTemp =
    forecast.current?.temperature_2m !== undefined
      ? `${Math.round(forecast.current.temperature_2m)}°`
      : '--°';

  return (
    <div className="w-full p-3.5 flex flex-col gap-3 select-none">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 pt-0.5">
          <div className="flex items-baseline gap-1.5 leading-none">
            <span className="tabular-display text-[40px] font-semibold tracking-[-0.03em] text-[var(--island-text-primary)]">
              {hour12}:{mins}
            </span>
            <span className="text-[15px] font-semibold text-[var(--island-text-secondary)]">
              {suffix}
            </span>
          </div>
          <p className="mt-1 text-[13px] font-medium text-[var(--island-text-secondary)] truncate">
            {dateLabel}
          </p>
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              onOpenView('StudyHub', 'timetable');
            }}
            className="mt-1 text-[11.5px] font-medium text-[var(--island-text-tertiary)] hover:text-[var(--island-text-primary)] transition-colors truncate max-w-[205px] text-left block"
          >
            {nextAgendaLabel}
          </button>
        </div>

        <div className="flex flex-col items-end gap-1.5 shrink-0">
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              onOpenView('Weather');
            }}
            className="px-2.5 py-1.5 rounded-2xl bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] border border-[var(--island-hairline)] transition-colors text-right"
          >
            <div className="flex items-center justify-end gap-1.5 leading-none">
              <span className="tabular-display text-[20px] font-semibold text-[var(--island-text-primary)]">
                {currentTemp}
              </span>
              {renderWeatherIcon(
                forecast.current?.weather_code,
                forecast.current?.is_day,
                'w-4 h-4',
              )}
            </div>
            <div className="mt-0.5 text-[11px] font-medium text-[var(--island-text-secondary)] truncate max-w-[110px]">
              {settings.place.name}
            </div>
          </button>

          <div className="flex items-center gap-2.5 px-2 py-0.5 rounded-full bg-[var(--island-control)] text-[11.5px] tabular-display font-medium text-[var(--island-text-primary)]">
            <span className="inline-flex items-center gap-1" title="System Battery">
              {laptopBattery.charging ? (
                <BatteryCharging className="w-3.5 h-3.5 text-[var(--island-toggle-on)]" />
              ) : (
                <Battery className="w-3.5 h-3.5 text-[var(--island-text-secondary)]" />
              )}
              {laptopBattery.level}%
            </span>
            <span className="inline-flex items-center gap-1" title={headset.name}>
              {headset.connected ? (
                <>
                  <Bluetooth className="w-3.5 h-3.5" style={{color: accent}} />
                  {headset.battery}%
                </>
              ) : (
                <BluetoothOff className="w-3.5 h-3.5 text-[var(--island-text-tertiary)]" />
              )}
            </span>
          </div>
        </div>
      </div>

      {/* Apple Spotlight-style Smart Search + Voice + AI Ask Pill */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          e.stopPropagation();
          if (searchQuery.trim()) onAskAi(searchQuery.trim());
        }}
        onClick={(e) => e.stopPropagation()}
        className="relative"
      >
        <div className="flex items-center gap-1.5 pl-3 pr-1.5 py-1.5 rounded-full bg-[var(--island-input-bg)] border border-[var(--island-hairline)]">
          <Search
            className="w-3.5 h-3.5 shrink-0"
            style={{color: searchQuery.trim() ? accent : 'var(--island-text-tertiary)'}}
          />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Spotlight search or ask Gemini..."
            className="flex-1 min-w-0 bg-transparent text-[12.5px] text-[var(--island-text-primary)] placeholder:text-[var(--island-text-tertiary)] focus:outline-none"
          />
          <button
            type="button"
            onClick={onToggleVoice}
            aria-label={voiceListening ? 'Stop voice input' : 'Start voice input'}
            className={`w-6 h-6 rounded-full flex items-center justify-center transition-colors shrink-0 ${
              voiceListening
                ? 'bg-[var(--island-red)] text-white'
                : 'hover:bg-[var(--island-control-hover)] text-[var(--island-text-secondary)]'
            }`}
          >
            {voiceListening ? <MicOff className="w-3.5 h-3.5" /> : <Mic className="w-3.5 h-3.5" />}
          </button>
          <button
            type="submit"
            disabled={!searchQuery.trim()}
            aria-label="Ask Gemini AI"
            className="w-6 h-6 rounded-full flex items-center justify-center transition-colors shrink-0 disabled:opacity-40"
            style={{
              backgroundColor: searchQuery.trim() ? accent : 'var(--island-control)',
              color: searchQuery.trim() ? contrastInk(accent) : 'var(--island-text-tertiary)',
            }}
          >
            <ArrowUp className="w-3.5 h-3.5 stroke-[2.25]" />
          </button>
        </div>

        {smartHits.length > 0 && (
          <div className="mt-1.5 max-h-[124px] overflow-y-auto island-scroll rounded-2xl bg-[var(--island-card-solid)] border border-[var(--island-hairline)] p-1 flex flex-col gap-0.5 shadow-lg">
            {smartHits.slice(0, 4).map((hit) => (
              <button
                key={hit.id}
                type="button"
                onClick={() => {
                  if (hit.actionId) onQuickAction(hit.actionId);
                  else if (hit.view) onOpenView(hit.view, hit.studyTab);
                  onSearchChange('');
                }}
                className="w-full px-2.5 py-1.5 rounded-xl hover:bg-[var(--island-control-hover)] flex items-center justify-between gap-2 text-left"
              >
                <div className="min-w-0">
                  <div className="text-[12px] font-medium text-[var(--island-text-primary)] truncate">
                    {hit.title}
                  </div>
                  <div className="text-[10.5px] text-[var(--island-text-tertiary)] truncate">
                    {hit.subtitle}
                  </div>
                </div>
                <span className="text-[10.5px] font-medium text-[var(--island-text-secondary)] shrink-0">
                  {hit.category}
                </span>
              </button>
            ))}
          </div>
        )}
      </form>
    </div>
  );
};
