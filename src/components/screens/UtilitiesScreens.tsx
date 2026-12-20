import React, {useRef, useState} from 'react';
import {
  Activity,
  Bell,
  Download,
  MapPin,
  Pin,
  QrCode,
  ShieldCheck,
  Trash2,
  X,
} from 'lucide-react';
import {contrastInk} from '../../data/defaults';
import type {
  ClipboardEntry,
  IslandSettings,
  NotificationItem,
  Place,
  SystemStats,
  WeatherForecast,
} from '../../types/island';
import {formatDuration} from '../../utils/lrc';
import {AppleToggle, IOSGroupCard, IslandHeader} from '../IslandPrimitives';
import {renderWeatherIcon} from './ClockScreen';

export const ClipboardScreen: React.FC<{
  entries: ClipboardEntry[];
  consent: boolean;
  onToggleConsent: () => void;
  onPin: (id: string) => void;
  onDelete: (id: string) => void;
  onClear: () => void;
  onCaptureCurrent: (text: string) => void;
  onBack: () => void;
  onClose: () => void;
  accent: string;
}> = ({
  entries,
  consent,
  onToggleConsent,
  onPin,
  onDelete,
  onClear,
  onCaptureCurrent,
  onBack,
  onClose,
  accent,
}) => {
  const [search, setSearch] = useState('');
  const [copiedId, setCopiedId] = useState('');
  const [manualText, setManualText] = useState('');

  const filtered = entries.filter((e) =>
    e.text.toLowerCase().includes(search.trim().toLowerCase()),
  );

  return (
    <div className="w-full flex flex-col select-none" onClick={(e) => e.stopPropagation()}>
      <IslandHeader
        title="Clipboard History"
        onBack={onBack}
        accent={accent}
        rightSlot={<div className="flex items-center gap-2">
          {consent && <details className="relative">
            <summary className="list-none cursor-pointer" aria-label="Clipboard privacy options">···</summary>
            <button type="button" onClick={onToggleConsent} className="absolute z-10 right-0 top-full whitespace-nowrap rounded-lg bg-[var(--island-control)] px-2 py-1 text-xs">Turn off capture</button>
          </details>}
          <button type="button" onClick={onClose} aria-label="Close Clipboard History"><X className="w-4 h-4" /></button>
        </div>}
      />

      <IOSGroupCard className="mx-3 mb-3 p-2.5 flex flex-col gap-2">
        {!consent ? (
          <div className="py-4 px-2 text-center flex flex-col items-center gap-2">
            <div className="w-10 h-10 rounded-2xl bg-[#32ADE6]/16 flex items-center justify-center">
              <ShieldCheck className="w-5 h-5 text-[#32ADE6]" />
            </div>
            <div className="text-[13.5px] font-semibold text-[var(--island-text-primary)]">
              Privacy-Protected Clipboard History
            </div>
            <p className="text-[11.5px] text-[var(--island-text-secondary)] max-w-[290px]">
              This preview captures copied text here. Use the Windows app for system-wide text, file, and image capture.
            </p>
            <button
              type="button"
              onClick={onToggleConsent}
              className="mt-1 px-4 py-1.5 rounded-full text-[12px] font-semibold"
              style={{backgroundColor: accent, color: contrastInk(accent)}}
            >
              Enable Clipboard History
            </button>
          </div>
        ) : (
          <>
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter clipboard snippets..."
              className="px-3 py-1 rounded-full bg-[var(--island-input-bg)] border border-[var(--island-hairline)] text-[11.5px] text-[var(--island-text-primary)] focus:outline-none"
            />
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (!manualText.trim()) return;
                onCaptureCurrent(manualText.trim());
                setManualText('');
              }}
              className="flex items-center gap-1.5"
            >
              <input
                type="text"
                value={manualText}
                onChange={(e) => setManualText(e.target.value)}
                placeholder="Save snippet to history..."
                className="flex-1 px-3 py-1 rounded-full bg-[var(--island-input-bg)] border border-[var(--island-hairline)] text-[11.5px] text-[var(--island-text-primary)] focus:outline-none"
              />
              <button
                type="submit"
                className="px-3 py-1 rounded-full text-[11px] font-semibold"
                style={{backgroundColor: accent, color: contrastInk(accent)}}
              >
                Save
              </button>
            </form>
            <div className="max-h-[300px] overflow-y-auto island-scroll grid grid-cols-5 gap-1.5">
              {filtered.map((item) => (
                <div
                  key={item.id}
                  draggable
                  onDragStart={(e) => {
                    e.dataTransfer.setData('application/x-island-owned', '1');
                    e.dataTransfer.setData('text/plain', item.text);
                    e.dataTransfer.effectAllowed = 'copy';
                  }}
                  className="px-2.5 py-1.5 rounded-xl bg-[var(--island-control)] flex flex-col items-center justify-between gap-1 min-w-0"
                >
                  <button type="button"
                    onClick={async () => {
                      try {
                        await navigator.clipboard.writeText(item.text);
                        setCopiedId(item.id);
                        window.setTimeout(() => setCopiedId(''), 1200);
                      } catch {
                        // ignore
                      }
                    }}
                    className="line-clamp-2 min-h-[44px] w-full break-words text-[12px] text-[var(--island-text-primary)]" title={item.text}>
                    {copiedId === item.id ? 'Copied' : item.text}
                  </button>
                  <div className="flex items-center gap-1 shrink-0">
                    <button
                      type="button"
                      onClick={() => onPin(item.id)}
                      className="p-1"
                      style={{color: item.pinned ? accent : 'var(--island-text-tertiary)'}}
                    >
                      <Pin className="w-3 h-3" />
                    </button>
                    <button
                      type="button"
                      onClick={() => onDelete(item.id)}
                      className="p-1 text-[var(--island-text-tertiary)] hover:text-[var(--island-red)]"
                    >
                      <Trash2 className="w-3 h-3" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </>
        )}
        {consent && entries.length > 0 && (
          <button type="button" className="self-end px-3 py-1 text-xs text-[var(--island-red)]"
            onClick={onClear}>Clear all</button>
        )}
      </IOSGroupCard>
    </div>
  );
};

export const WeatherScreen: React.FC<{
  place: Place;
  forecast: WeatherForecast;
  onRefresh: () => void;
  onOpenPlace: () => void;
  onBack: () => void;
  accent: string;
}> = ({place, forecast, onRefresh, onOpenPlace, onBack, accent}) => {
  const cur = forecast.current;
  const hourly = forecast.hourly;

  return (
    <div className="w-full flex flex-col select-none" onClick={(e) => e.stopPropagation()}>
      <IslandHeader
        title="Weather"
        onBack={onBack}
        accent={accent}
        rightSlot={
          <button
            type="button"
            onClick={onOpenPlace}
            className="px-2.5 py-1 rounded-full bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] text-[12px] font-semibold flex items-center gap-1"
            style={{color: accent}}
          >
            <MapPin className="w-3 h-3" />
            <span>{place.name}</span>
          </button>
        }
      />

      {!cur ? (
        <div className="p-6 text-center flex flex-col items-center gap-2">
          <p className="text-[13px] text-[var(--island-text-secondary)]">
            {forecast.error ? 'Forecast unavailable right now.' : 'Getting the forecast…'}
          </p>
          <button
            type="button"
            onClick={onRefresh}
            className="px-3.5 py-1.5 rounded-full bg-[var(--island-control)] text-[12px] font-semibold"
            style={{color: accent}}
          >
            Refresh
          </button>
        </div>
      ) : (
        <div className="px-3 pb-3 flex flex-col gap-2.5">
          {/* iOS Weather Atmospheric Summary Card */}
          <div className="rounded-2xl px-3.5 py-2.5 bg-gradient-to-br from-[#0A84FF]/14 via-[#64D2FF]/8 to-transparent border border-[var(--island-hairline)] flex items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              {renderWeatherIcon(cur.weather_code, cur.is_day, 'w-11 h-11')}
              <span className="tabular-display text-[36px] font-light tracking-tight text-[var(--island-text-primary)] leading-none">
                {Math.round(cur.temperature_2m)}°
              </span>
            </div>
            <div className="text-right">
              <div className="text-[14px] font-semibold text-[var(--island-text-primary)]">
                {cur.weather_code === 0 ? 'Clear' : cur.weather_code <= 3 ? 'Partly cloudy' : 'Overcast'}
              </div>
              <div className="text-[11.5px] text-[var(--island-text-secondary)] tabular-display">
                Feels like {Math.round(cur.apparent_temperature)}°
              </div>
              <div className="text-[11.5px] text-[var(--island-text-secondary)] tabular-display">
                Wind {cur.wind_speed_10m} m/s
              </div>
            </div>
          </div>

          {hourly && (
            <div className="grid grid-cols-5 gap-1.5">
              {hourly.time.slice(1, 6).map((stamp, idx) => (
                <div
                  key={stamp}
                  className="py-2 rounded-2xl bg-[var(--island-card)] border border-[var(--island-hairline)] flex flex-col items-center gap-1"
                >
                  <span className="text-[10.5px] tabular-display font-medium text-[var(--island-text-secondary)]">
                    {stamp.slice(-5)}
                  </span>
                  {renderWeatherIcon(hourly.weather_code[idx + 1], hourly.is_day[idx + 1], 'w-5 h-5')}
                  <span className="text-[12.5px] tabular-display font-semibold text-[var(--island-text-primary)]">
                    {Math.round(hourly.temperature_2m[idx + 1])}°
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export const PlaceScreen: React.FC<{
  onSelectPlace: (place: Place) => void;
  onUseBrowserLocation: () => void;
  onBack: () => void;
  accent: string;
}> = ({onSelectPlace, onUseBrowserLocation, onBack, accent}) => {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<Place[]>([]);
  const [searching, setSearching] = useState(false);

  const handleSearch = async (value: string) => {
    setQuery(value);
    if (value.trim().length < 2) {
      setResults([]);
      return;
    }
    setSearching(true);
    try {
      const res = await fetch(`/api/weather/search?q=${encodeURIComponent(value.trim())}`);
      const data = (await res.json()) as {results?: Place[]};
      setResults(data.results ?? []);
    } catch {
      setResults([]);
    } finally {
      setSearching(false);
    }
  };

  return (
    <div className="w-full flex flex-col select-none" onClick={(e) => e.stopPropagation()}>
      <IslandHeader title="Choose a city" onBack={onBack} accent={accent} />
      <div className="px-3.5 pb-2">
        <input
          type="text"
          value={query}
          onChange={(e) => void handleSearch(e.target.value)}
          placeholder="Type a city name..."
          autoFocus
          className="w-full px-3.5 py-2 rounded-full bg-[var(--island-input-bg)] border border-[var(--island-hairline)] text-[13px] text-[var(--island-text-primary)] placeholder:text-[var(--island-text-tertiary)] focus:outline-none"
        />
      </div>
      <div className="px-3.5 pb-2 flex flex-col gap-1 max-h-[180px] overflow-y-auto island-scroll">
        {searching && (
          <p className="py-4 text-center text-[12px] text-[var(--island-text-secondary)]">Searching…</p>
        )}
        {!searching && results.length === 0 && (
          <p className="py-6 text-center text-[12px] text-[var(--island-text-secondary)]">
            {query.trim().length >= 2 ? 'No matching places' : 'Search any city worldwide'}
          </p>
        )}
        {results.map((p) => (
          <button
            key={`${p.id}-${p.name}`}
            type="button"
            onClick={() => onSelectPlace(p)}
            className="px-3 py-2 rounded-xl bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] flex items-center justify-between gap-2 text-left"
          >
            <span className="text-[13px] font-medium text-[var(--island-text-primary)] truncate">
              {p.name}
            </span>
            <span className="text-[11px] text-[var(--island-text-secondary)] truncate max-w-[140px]">
              {p.region}
            </span>
          </button>
        ))}
      </div>
      <div className="px-3.5 pb-3">
        <button
          type="button"
          onClick={onUseBrowserLocation}
          className="w-full py-2 rounded-full bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] text-[12.5px] font-semibold flex items-center justify-center gap-1.5"
          style={{color: accent}}
        >
          <MapPin className="w-3.5 h-3.5" />
          <span>Use Current Location</span>
        </button>
      </div>
    </div>
  );
};

export const ResourcesScreen: React.FC<{
  stats: SystemStats;
  mode: IslandSettings['mode'];
  accent: string;
  onBack: () => void;
}> = ({stats, mode, accent, onBack}) => {
  const gaugeCol = (pct: number) =>
    pct >= 90 ? 'var(--island-red)' : pct >= 75 ? 'var(--island-orange)' : accent;

  const r = 30;
  const circ = 2 * Math.PI * r;

  return (
    <div className="w-full flex flex-col select-none" onClick={(e) => e.stopPropagation()}>
      <IslandHeader title="System Monitor" onBack={onBack} accent={accent} />
      {mode === 'Game' ? (
        <p className="py-12 text-center text-[13px] font-medium text-[var(--island-orange)]">
          Polling paused in Game mode
        </p>
      ) : (
        <div className="px-3.5 pb-3.5 flex flex-col gap-2.5">
          <div className="grid grid-cols-2 gap-3">
            {[
              {
                label: 'CPU',
                pct: stats.cpuPercent,
                sub: `${stats.cpuCores} cores`,
              },
              {
                label: 'RAM',
                pct: stats.ramPercent,
                sub: `${stats.ramUsedGb.toFixed(1)} / ${stats.ramTotalGb.toFixed(0)} GB`,
              },
            ].map((g) => {
              const col = gaugeCol(g.pct);
              return (
                <div
                  key={g.label}
                  className="py-2 rounded-2xl bg-[var(--island-card)] border border-[var(--island-hairline)] flex flex-col items-center"
                >
                  <div className="relative w-[72px] h-[72px] flex items-center justify-center">
                    <svg className="w-[72px] h-[72px] -rotate-90" viewBox="0 0 74 74">
                      <circle
                        cx="37"
                        cy="37"
                        r={r}
                        stroke="var(--island-track)"
                        strokeWidth="6"
                        fill="none"
                      />
                      <circle
                        cx="37"
                        cy="37"
                        r={r}
                        stroke={col}
                        strokeWidth="6"
                        fill="none"
                        strokeLinecap="round"
                        strokeDasharray={circ}
                        strokeDashoffset={circ * (1 - Math.min(1, g.pct / 100))}
                      />
                    </svg>
                    <div className="absolute inset-0 flex flex-col items-center justify-center">
                      <span className="tabular-display text-[15px] font-semibold text-[var(--island-text-primary)] leading-none">
                        {Math.round(g.pct)}%
                      </span>
                      <span className="text-[10px] font-medium text-[var(--island-text-secondary)] mt-0.5">
                        {g.label}
                      </span>
                    </div>
                  </div>
                  <span className="text-[11px] tabular-display text-[var(--island-text-tertiary)] mt-1">
                    {g.sub}
                  </span>
                </div>
              );
            })}
          </div>

          <IOSGroupCard className="p-2.5">
            <div className="flex items-center justify-between text-[11px] mb-1.5">
              <span className="font-medium text-[var(--island-text-tertiary)]">CPU load history</span>
              <span className="tabular-display font-semibold" style={{color: gaugeCol(stats.ramPercent)}}>
                RAM {Math.round(stats.ramPercent)}%
              </span>
            </div>
            <div className="h-6 flex items-end gap-[3px]">
              {(stats.historyCpu.length > 0 ? stats.historyCpu : [18, 22, 20, 26, 24]).map(
                (sample, idx) => (
                  <div
                    key={idx}
                    className="flex-1 rounded-sm transition-all"
                    style={{
                      height: `${Math.max(15, Math.min(100, sample))}%`,
                      backgroundColor: gaugeCol(sample),
                    }}
                  />
                ),
              )}
            </div>
          </IOSGroupCard>
        </div>
      )}
    </div>
  );
};

export const QrScreen: React.FC<{
  onBack: () => void;
  onDecoded: (value: string) => void;
  accent: string;
}> = ({onBack, onDecoded, accent}) => {
  const [status, setStatus] = useState('Select an image or copy a quick QR payload');
  const fileRef = useRef<HTMLInputElement>(null);

  const handleImageFile = async (file: File) => {
    const BarcodeDetectorCtor = (
      window as unknown as {
        BarcodeDetector?: new (opts: {formats: string[]}) => {
          detect: (img: ImageBitmap) => Promise<Array<{rawValue?: string}>>;
        };
      }
    ).BarcodeDetector;
    if (BarcodeDetectorCtor) {
      try {
        const bitmap = await createImageBitmap(file);
        const detector = new BarcodeDetectorCtor({formats: ['qr_code']});
        const hits = await detector.detect(bitmap);
        if (hits[0]?.rawValue) {
          await navigator.clipboard.writeText(hits[0].rawValue).catch(() => undefined);
          setStatus(`Copied: ${hits[0].rawValue}`);
          onDecoded(hits[0].rawValue);
          return;
        }
        setStatus('No QR code detected in selected image.');
        return;
      } catch {
        setStatus('Could not decode image in this browser.');
        return;
      }
    }
    setStatus('Native desktop ZXing QR screen capture runs on Windows PySide6; web browser BarcodeDetector unavailable here.');
  };

  return (
    <div className="w-full flex flex-col select-none" onClick={(e) => e.stopPropagation()}>
      <IslandHeader title="Screen QR Code" onBack={onBack} accent={accent} />
      <div className="px-3.5 pb-3.5 flex flex-col gap-2">
        <input
          ref={fileRef}
          type="file"
          accept="image/*"
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) void handleImageFile(f);
            e.target.value = '';
          }}
        />
        <button
          type="button"
          onClick={() => fileRef.current?.click()}
          className="w-full py-2.5 px-3 rounded-2xl bg-[var(--island-card)] hover:bg-[var(--island-control-hover)] border border-[var(--island-hairline)] flex items-center justify-between text-[13px] font-semibold text-[var(--island-text-primary)]"
        >
          <span>Scan Screenshot / Image</span>
          <QrCode className="w-4 h-4" style={{color: accent}} />
        </button>
        <p className="text-[11px] text-[var(--island-text-secondary)] leading-relaxed">{status}</p>
      </div>
    </div>
  );
};

export const NotificationsScreen: React.FC<{
  notifications: NotificationItem[];
  dnd: boolean;
  onToggleDnd: () => void;
  onMarkAllRead: () => void;
  onClearAll: () => void;
  onBack: () => void;
  accent: string;
}> = ({notifications, dnd, onToggleDnd, onMarkAllRead, onClearAll, onBack, accent}) => (
  <div className="w-full flex flex-col select-none" onClick={(e) => e.stopPropagation()}>
    <IslandHeader
      title="Notifications"
      onBack={onBack}
      accent={accent}
      rightSlot={
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={onMarkAllRead}
            className="px-2.5 py-1 rounded-full bg-[var(--island-control)] text-[11px] font-medium text-[var(--island-text-secondary)]"
          >
            Read all
          </button>
          {notifications.length > 0 && (
            <button
              type="button"
              onClick={onClearAll}
              className="px-2.5 py-1 rounded-full bg-[var(--island-control)] text-[11px] font-semibold text-[var(--island-red)]"
            >
              Clear
            </button>
          )}
        </div>
      }
    />
    <div className="mx-3 mb-2 px-3 py-1.5 rounded-2xl bg-[var(--island-card)] border border-[var(--island-hairline)] flex items-center justify-between text-[12.5px]">
      <span className="font-medium text-[var(--island-text-primary)]">Do Not Disturb</span>
      <AppleToggle checked={dnd} onChange={onToggleDnd} accent={accent} label="Do Not Disturb" />
    </div>
    <div className="px-3 pb-3 flex flex-col gap-1.5 max-h-[190px] overflow-y-auto island-scroll">
      {notifications.length === 0 ? (
        <p className="py-6 text-center text-[12px] text-[var(--island-text-secondary)]">
          No notifications
        </p>
      ) : (
        notifications.map((n) => (
          <div
            key={n.id}
            className="p-2.5 rounded-2xl bg-[var(--island-card)] border border-[var(--island-hairline)] flex items-start gap-2.5"
          >
            <div
              className="w-7 h-7 rounded-[8px] flex items-center justify-center shrink-0 text-white mt-0.5"
              style={{backgroundColor: n.priority === 'high' ? 'var(--island-red)' : accent}}
            >
              <Bell className="w-3.5 h-3.5" />
            </div>
            <div className="min-w-0 flex-1">
              <div className="flex items-center justify-between gap-2">
                <span className="text-[11px] font-semibold" style={{color: n.priority === 'high' ? 'var(--island-red)' : accent}}>
                  {n.app}
                </span>
                <span className="text-[10px] tabular-display text-[var(--island-text-tertiary)]">
                  {new Date(n.createdAt).toLocaleTimeString([], {hour: '2-digit', minute: '2-digit'})}
                </span>
              </div>
              <div className="text-[12.5px] font-semibold text-[var(--island-text-primary)] truncate">
                {n.title}
              </div>
              <div className="text-[11px] text-[var(--island-text-secondary)]">{n.detail}</div>
            </div>
          </div>
        ))
      )}
    </div>
  </div>
);
