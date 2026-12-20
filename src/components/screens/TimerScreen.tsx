import React from 'react';
import {Check, ChevronLeft, Hourglass, Minus, Pause, Play, Plus, Square} from 'lucide-react';
import type {PomodoroPhase} from '../../types/island';
import {formatDuration} from '../../utils/lrc';

interface TimerScreenProps {
  mode: 'setup' | 'compact' | 'expanded' | 'finished';
  setupMinutes: number;
  remainingSeconds: number;
  totalSeconds: number;
  running: boolean;
  timerMode: 'timer' | 'pomodoro';
  pomodoroPhase: PomodoroPhase;
  accent: string;
  dnd: boolean;
  onChangeMinutes: (mins: number) => void;
  onStart: () => void;
  onStartPomodoro: () => void;
  onTogglePause: () => void;
  onStop: () => void;
  onDismissFinished: () => void;
  onBack: () => void;
}

export const TimerScreen: React.FC<TimerScreenProps> = ({
  mode,
  setupMinutes,
  remainingSeconds,
  totalSeconds,
  running,
  timerMode,
  pomodoroPhase,
  accent,
  dnd,
  onChangeMinutes,
  onStart,
  onStartPomodoro,
  onTogglePause,
  onStop,
  onDismissFinished,
  onBack,
}) => {
  const timerColor = remainingSeconds <= 10 && totalSeconds > 0 ? '#FF453A' : '#FF9F0A';
  const fraction = totalSeconds > 0 ? Math.max(0, Math.min(1, remainingSeconds / totalSeconds)) : 1;

  if (mode === 'setup') {
    return (
      <div
        className="w-full flex flex-col select-none px-3.5 pt-2.5 pb-3"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center gap-2.5 pb-1">
          <button
            type="button"
            onClick={onBack}
            aria-label="Back"
            className="w-7 h-7 rounded-full flex items-center justify-center bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] transition-transform active:scale-95 shrink-0"
          >
            <ChevronLeft className="w-4 h-4 stroke-[2.25]" style={{color: accent}} />
          </button>
          <h2 className="text-[15.5px] font-semibold tracking-tight text-[var(--island-text-primary)]">
            Timer
          </h2>
        </div>

        {/* Time Stepper Row */}
        <div className="mt-2.5 flex items-center justify-between px-0.5">
          <button
            type="button"
            onClick={() => onChangeMinutes(Math.max(1, setupMinutes - 1))}
            aria-label="Subtract a minute"
            className="w-11 h-9 rounded-xl bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] flex items-center justify-center transition-colors active:scale-95"
          >
            <Minus className="w-4 h-4 stroke-[2.25]" style={{color: accent}} />
          </button>
          <div className="tabular-display text-[32px] font-semibold tracking-tight text-[var(--island-text-primary)] leading-none">
            {String(setupMinutes).padStart(2, '0')}:00
          </div>
          <button
            type="button"
            onClick={() => onChangeMinutes(Math.min(99, setupMinutes + 1))}
            aria-label="Add a minute"
            className="w-11 h-9 rounded-xl bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] flex items-center justify-center transition-colors active:scale-95"
          >
            <Plus className="w-4 h-4 stroke-[2.25]" style={{color: accent}} />
          </button>
        </div>

        {/* Preset Duration Pills */}
        <div className="mt-3 grid grid-cols-3 gap-2">
          {[5, 10, 25].map((m) => {
            const active = setupMinutes === m;
            return (
              <button
                key={m}
                type="button"
                onClick={() => onChangeMinutes(m)}
                className="h-8 rounded-xl bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] px-2 flex items-center justify-center gap-1.5 text-[12.5px] font-semibold transition-colors active:scale-[0.98] whitespace-nowrap"
              >
                {active && (
                  <Check className="w-3.5 h-3.5 shrink-0 stroke-[2.5]" style={{color: accent}} />
                )}
                <span style={{color: active ? 'var(--island-text-primary)' : accent}}>
                  {m} min
                </span>
              </button>
            );
          })}
        </div>

        {/* Bottom Dual Action Row */}
        <div className="mt-2.5 grid grid-cols-2 gap-2">
          <button
            type="button"
            onClick={onStart}
            className="h-9 rounded-xl flex items-center justify-center text-[13px] font-semibold transition-transform active:scale-[0.98]"
            style={{backgroundColor: '#FF9F0A', color: '#000000'}}
          >
            Start
          </button>
          <button
            type="button"
            onClick={onStartPomodoro}
            className="h-9 rounded-xl bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] flex items-center justify-center text-[12.5px] font-semibold transition-colors active:scale-[0.98] whitespace-nowrap"
            style={{color: accent}}
          >
            Pomodoro 25/5
          </button>
        </div>
      </div>
    );
  }

  if (mode === 'finished') {
    return (
      <button
        type="button"
        onClick={(e) => {
          e.stopPropagation();
          onDismissFinished();
        }}
        className={`w-full h-full px-4 flex items-center gap-3.5 text-left ${
          !dnd ? 'animate-pulse' : ''
        }`}
      >
        <div className="w-11 h-11 rounded-full border-[3px] border-[var(--island-red)] flex items-center justify-center shrink-0">
          <Hourglass className="w-5 h-5 text-[var(--island-red)]" />
        </div>
        <div className="min-w-0">
          <div className="text-[17px] font-semibold text-[var(--island-text-primary)]">
            Time’s up
          </div>
          <div className="text-[12px] text-[var(--island-text-secondary)]">
            Click to dismiss · Pomodoro cycle recorded
          </div>
        </div>
      </button>
    );
  }

  const radius = mode === 'expanded' ? 22 : 12;
  const circ = 2 * Math.PI * radius;

  if (mode === 'compact') {
    return (
      <div className="w-full h-full px-2.5 flex items-center justify-between gap-2 select-none">
        <div className="relative w-7 h-7 flex items-center justify-center shrink-0">
          <svg className="w-7 h-7 -rotate-90" viewBox="0 0 28 28">
            <circle cx="14" cy="14" r={radius} stroke="var(--island-track)" strokeWidth="2.5" fill="none" />
            <circle
              cx="14"
              cy="14"
              r={radius}
              stroke={timerColor}
              strokeWidth="2.5"
              fill="none"
              strokeLinecap="round"
              strokeDasharray={circ}
              strokeDashoffset={circ * (1 - fraction)}
            />
          </svg>
          <Hourglass className="w-3 h-3 absolute" style={{color: timerColor}} />
        </div>
        <span
          className="tabular-display text-[17px] font-semibold tracking-tight pr-1"
          style={{color: timerColor, opacity: running ? 1 : 0.65}}
        >
          {formatDuration(remainingSeconds)}
        </span>
      </div>
    );
  }

  return (
    <div
      className="w-full h-full px-4 flex items-center justify-between gap-3 select-none"
      onClick={(e) => e.stopPropagation()}
    >
      <div className="flex items-center gap-2.5 shrink-0">
        <button
          type="button"
          onClick={onStop}
          aria-label="Stop timer"
          className="w-12 h-12 rounded-2xl bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] flex items-center justify-center transition-transform active:scale-95"
        >
          <Square className="w-5 h-5 fill-current" style={{color: timerColor}} />
        </button>

        <button
          type="button"
          onClick={onTogglePause}
          aria-label={running ? 'Pause timer' : 'Resume timer'}
          className="relative w-12 h-12 rounded-full bg-[var(--island-card-solid)] flex items-center justify-center transition-transform active:scale-95"
        >
          <svg className="w-12 h-12 -rotate-90" viewBox="0 0 52 52">
            <circle cx="26" cy="26" r={radius} stroke="var(--island-track)" strokeWidth="3.5" fill="none" />
            <circle
              cx="26"
              cy="26"
              r={radius}
              stroke={timerColor}
              strokeWidth="3.5"
              fill="none"
              strokeLinecap="round"
              strokeDasharray={circ}
              strokeDashoffset={circ * (1 - fraction)}
            />
          </svg>
          {running ? (
            <Pause className="w-4 h-4 absolute fill-current" style={{color: timerColor}} />
          ) : (
            <Play className="w-4 h-4 absolute fill-current ml-0.5" style={{color: timerColor}} />
          )}
        </button>
      </div>

      <div className="w-px h-11 bg-[var(--island-hairline)]" />

      <div className="text-right min-w-0">
        <div
          className="tabular-display text-[32px] font-semibold leading-none tracking-tight"
          style={{color: timerColor, opacity: running ? 1 : 0.65}}
        >
          {formatDuration(remainingSeconds, true)}
        </div>
        <div className="mt-1 text-[11px] font-medium text-[var(--island-text-secondary)]">
          {timerMode === 'timer'
            ? 'Timer'
            : pomodoroPhase === 'focus'
              ? 'Pomodoro Focus'
              : pomodoroPhase === 'shortBreak'
                ? 'Short Break'
                : 'Long Break'}
        </div>
      </div>
    </div>
  );
};
