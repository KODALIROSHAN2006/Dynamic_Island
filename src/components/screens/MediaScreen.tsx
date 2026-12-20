import React, {useMemo, useState} from 'react';
import {Pause, Play, SkipBack, SkipForward, Volume2, VolumeX} from 'lucide-react';
import type {IslandSettings, MediaTrack} from '../../types/island';
import {formatDuration} from '../../utils/lrc';
import {AlbumArtThumb, CapsuleSlider} from '../IslandPrimitives';

interface MediaScreenProps {
  mode: 'compact' | 'expanded';
  track: MediaTrack;
  playing: boolean;
  position: number;
  bands: number[];
  appVolume: number;
  appMuted: boolean;
  headsetBattery?: number;
  settings: IslandSettings;
  accent: string;
  timerRemaining: number;
  onTogglePlay: () => void;
  onPrev: () => void;
  onNext: () => void;
  onSeek: (sec: number) => void;
  onAppVolumeChange: (val: number) => void;
  onToggleAppMute: () => void;
  onOpenTimerBig: () => void;
}

const PlayerBackdrop: React.FC<{
  variant: IslandSettings['background'];
  accent: string;
  moving: boolean;
}> = ({variant, accent, moving}) => {
  const mode = variant === 'Nebula Haze' ? 'nebula' : variant === 'Rising Embers' ? 'embers' : 'stars';
  return (
    <div
      aria-hidden="true"
      className={'music-stage music-stage-' + mode + (moving ? '' : ' music-stage-paused')}
      style={{color: accent}}
    >
      {mode === 'nebula' ? <><div className="nebula-cloud nebula-violet" />
        <div className="nebula-cloud nebula-blue" /><div className="nebula-cloud nebula-teal" /></>
        : Array.from({length: mode === 'stars' ? 29 : 23}, (_, i) => {
        const depth = (i * 37 % 29) / 28;
        const span = 6.6 + (1 - depth) * 10;
        return <i key={i} aria-hidden="true"
          className={'music-particle' + (mode === 'stars' && depth > 0.73 ? ' spark' : '')}
          style={{
            '--along': ((i * 67 + 19) % 94 + 3) + '%',
            '--particle-size': (1 + depth * 2.6) + 'px',
            '--tail-size': (6 + depth * 22) + 'px',
            '--particle-alpha': 0.27 + depth * 0.62,
            animationDuration: span + 's',
            animationDelay: -((i * 3.13) % span) + 's',
          } as React.CSSProperties} />;
      })}
    </div>
  );
};

export const MediaScreen: React.FC<MediaScreenProps> = ({
  mode,
  track,
  playing,
  position,
  bands,
  appVolume,
  appMuted,
  headsetBattery,
  settings,
  accent,
  timerRemaining,
  onTogglePlay,
  onPrev,
  onNext,
  onSeek,
  onAppVolumeChange,
  onToggleAppMute,
  onOpenTimerBig,
}) => {
  const [hoverSeekX, setHoverSeekX] = useState<number | null>(null);

  const activeLyricIdx = useMemo(() => {
    if (track.lyrics.length === 0) return -1;
    let idx = -1;
    for (let i = 0; i < track.lyrics.length; i++) {
      if (track.lyrics[i].time <= position) idx = i;
      else break;
    }
    return idx;
  }, [track.lyrics, position]);

  if (mode === 'compact') {
    const activeLine =
      activeLyricIdx >= 0
        ? track.lyrics[activeLyricIdx].text
        : track.title;

    return (
      <div className="w-full h-full px-2 flex items-center justify-between gap-2 select-none">
        <div className="flex items-center gap-2 min-w-0">
          <AlbumArtThumb track={track} sizeClass="w-6 h-6" roundedClass="rounded-[7px]" />
          <span className="text-[12.5px] font-medium text-[var(--island-text-primary)] truncate max-w-[132px]">
            {activeLine}
          </span>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          {settings.mode !== 'Game' && (
            <div className="flex items-center gap-[3px] h-5" aria-hidden="true">
              {bands.slice(0, 5).map((b, idx) => {
                const val = settings.mode === 'Economy' && playing ? 0.35 : b;
                const h = settings.bars === 'Dots' ? 4 : Math.max(4, Math.round(18 * val));
                return (
                  <span
                    key={idx}
                    className="w-[3px] rounded-full transition-[height] duration-100"
                    style={{height: h, backgroundColor: accent}}
                  />
                );
              })}
            </div>
          )}
          {timerRemaining > 0 && (
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                onOpenTimerBig();
              }}
              className="px-2 py-0.5 rounded-full text-[11.5px] tabular-display font-semibold bg-[var(--island-control)]"
              style={{color: 'var(--island-orange)'}}
            >
              {formatDuration(timerRemaining)}
            </button>
          )}
        </div>
      </div>
    );
  }

  const length = Math.max(1, track.duration);
  const progressPct = Math.max(0, Math.min(100, (position / length) * 100));

  return (
    <div className="music-player-dark relative isolate w-full p-2.5 flex flex-col gap-2 select-none" onClick={(e) => e.stopPropagation()}>
      {settings.mode !== 'Game' && (
        <PlayerBackdrop variant={settings.background} accent={accent} moving={playing && settings.mode !== 'Economy'} />
      )}
      <div className="relative rounded-[20px] p-2.5 border border-[var(--island-hairline)] overflow-hidden flex items-center justify-between gap-3 music-stage-track">
        <div className="flex items-center gap-3 min-w-0 relative z-10">
          <AlbumArtThumb track={track} sizeClass="w-[66px] h-[66px]" roundedClass="rounded-[13px]" />
          <div className="min-w-0">
            <h3 className="text-[16.5px] font-semibold tracking-tight text-[var(--island-text-primary)] truncate">
              {track.title}
            </h3>
            <p className="text-[13px] font-medium text-[var(--island-text-secondary)] truncate">
              {track.artist}
            </p>
          </div>
        </div>

        <div className="flex flex-col items-end gap-1.5 shrink-0 relative z-10 pr-1">
          {settings.mode !== 'Game' && (
            <div className="flex items-center gap-[3px] h-6" aria-hidden="true">
              {bands.slice(0, 5).map((b, idx) => {
                const val = settings.mode === 'Economy' && playing ? 0.35 : b;
                const h = settings.bars === 'Dots' ? 4 : Math.max(4, Math.round(22 * val));
                return (
                  <span
                    key={idx}
                    className="w-1 rounded-full transition-[height] duration-100"
                    style={{height: h, backgroundColor: accent}}
                  />
                );
              })}
            </div>
          )}
          {headsetBattery !== undefined && (
            <span className="text-[11.5px] tabular-display font-medium text-[var(--island-text-secondary)]">
              {headsetBattery}%
            </span>
          )}
        </div>
      </div>

      {/* 3-line Synchronized Apple Music Live Lyrics */}
      <div className="px-2.5 py-0.5 text-left rounded-xl">
        {track.lyrics.length === 0 ? (
          <p className="text-[12.5px] text-[var(--island-text-tertiary)] py-3 text-center">
            No synchronized lyrics
          </p>
        ) : (
          <div className="flex flex-col gap-0.5">
            {[-1, 0, 1].map((offset) => {
              const targetIdx = (activeLyricIdx < 0 ? 0 : activeLyricIdx) + offset;
              const line = track.lyrics[targetIdx];
              if (!line) return <div key={offset} className="h-[19px]" />;
              const isActive = offset === 0;
              return (
                <div
                  key={offset}
                  className={`truncate transition-all duration-150 ${
                    isActive
                      ? 'text-[14.5px] font-semibold text-[var(--island-text-primary)]'
                      : 'text-[12.5px] font-medium text-[var(--island-text-secondary)] opacity-60'
                  }`}
                >
                  {line.text}
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Seek Scrubber + Lyric Tick Markers + Hover Preview Pill */}
      <div className="px-2 flex items-center gap-2.5">
        <span className="text-[11px] tabular-display text-[var(--island-text-secondary)] w-9">
          {formatDuration(position)}
        </span>
        <div
          className="relative flex-1 h-6 flex items-center cursor-pointer group"
          onMouseMove={(e) => {
            const rect = e.currentTarget.getBoundingClientRect();
            const frac = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
            setHoverSeekX(frac);
          }}
          onMouseLeave={() => setHoverSeekX(null)}
          onClick={(e) => {
            const rect = e.currentTarget.getBoundingClientRect();
            const frac = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
            onSeek(frac * length);
          }}
        >
          {hoverSeekX !== null && (
            <div
              className="absolute -top-7 -translate-x-1/2 px-2 py-0.5 rounded-lg text-[11px] tabular-display font-medium bg-[var(--island-card-solid)] text-[var(--island-text-primary)] border border-[var(--island-hairline)] shadow-sm pointer-events-none"
              style={{left: `${hoverSeekX * 100}%`}}
            >
              {formatDuration(hoverSeekX * length)}
            </div>
          )}
          <div className="w-full h-[5px] rounded-full bg-[var(--island-track)] relative overflow-hidden">
            <div
              className="h-full rounded-full"
              style={{width: `${progressPct}%`, backgroundColor: accent}}
            />
          </div>
          <div
            className={`absolute rounded-full bg-white shadow pointer-events-none -translate-x-1/2 transition-transform ${
              hoverSeekX !== null && settings.seekHover === 'Magnifier'
                ? 'w-4 h-4'
                : 'w-3 h-3'
            }`}
            style={{left: `${progressPct}%`}}
          />
        </div>
        <span className="text-[11px] tabular-display text-[var(--island-text-secondary)] w-9 text-right">
          {formatDuration(length)}
        </span>
      </div>

      {/* Bottom Controls: App Volume + Apple Music Transport */}
      <div className="px-1.5 pb-0.5 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <button
            type="button"
            onClick={onToggleAppMute}
            aria-label={appMuted ? 'Unmute media app' : 'Mute media app'}
            className="w-8 h-8 rounded-full bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] flex items-center justify-center shrink-0 transition-transform active:scale-95"
            style={{color: appMuted ? 'var(--island-red)' : accent}}
          >
            {appMuted ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
          </button>
          <CapsuleSlider
            value={appVolume}
            onChange={onAppVolumeChange}
            accent={accent}
            ariaLabel="Player Volume"
            className="w-20"
          />
        </div>

        <div className="flex items-center gap-1.5 shrink-0">
          <button
            type="button"
            onClick={onPrev}
            aria-label="Previous track"
            className="w-10 h-9 rounded-full hover:bg-[var(--island-control)] flex items-center justify-center text-[var(--island-text-primary)] active:scale-95 transition-all"
          >
            <SkipBack className="w-4 h-4 fill-current" />
          </button>
          <button
            type="button"
            onClick={onTogglePlay}
            aria-label={playing ? 'Pause' : 'Play'}
            className="w-11 h-9 rounded-full bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] flex items-center justify-center text-[var(--island-text-primary)] active:scale-95 transition-all"
          >
            {playing ? <Pause className="w-4 h-4 fill-current" /> : <Play className="w-4 h-4 fill-current ml-0.5" />}
          </button>
          <button
            type="button"
            onClick={onNext}
            aria-label="Next track"
            className="w-10 h-9 rounded-full hover:bg-[var(--island-control)] flex items-center justify-center text-[var(--island-text-primary)] active:scale-95 transition-all"
          >
            <SkipForward className="w-4 h-4 fill-current" />
          </button>
        </div>
      </div>
    </div>
  );
};
