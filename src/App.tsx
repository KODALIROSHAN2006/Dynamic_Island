import React, {useCallback, useEffect, useMemo, useRef, useState} from 'react';
import {DynamicIslandPill} from './components/DynamicIslandPill';
import {WorkbenchShell} from './components/WorkbenchShell';
import {
  createInitialStudyData,
  DEFAULT_CLIPBOARD,
  DEFAULT_NOTIFICATIONS,
  DEFAULT_SETTINGS,
  DEMO_TRACKS,
  resolveAccentHex,
} from './data/defaults';
import type {
  AiCitation,
  AiMessage,
  AiStatus,
  AiThread,
  AssignmentItem,
  CalendarEvent,
  ClipboardEntry,
  ExamItem,
  IslandSettings,
  IslandView,
  NotificationItem,
  Place,
  PomodoroPhase,
  QuickNote,
  ReminderItem,
  StudyTab,
  SystemStats,
  TimetableEntry,
  ToastNotice,
  TodoItem,
  WeatherForecast,
} from './types/island';
import {looksSensitiveClipboardText} from './utils/smartSearch';

function readStorage<T>(key: string, fallback: T): T {
  try {
    const raw = window.localStorage.getItem(key);
    if (!raw) return fallback;
    return JSON.parse(raw) as T;
  } catch {
    return fallback;
  }
}

function writeStorage<T>(key: string, value: T) {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Ignore storage quota errors
  }
}

function playSoftChime() {
  try {
    const AudioCtx =
      window.AudioContext ||
      (window as unknown as {webkitAudioContext?: typeof AudioContext}).webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    const notes = [587.33, 880];
    notes.forEach((freq, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.value = freq;
      const t = ctx.currentTime + idx * 0.14;
      gain.gain.setValueAtTime(0.0001, t);
      gain.gain.exponentialRampToValueAtTime(0.07, t + 0.02);
      gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.45);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(t);
      osc.stop(t + 0.48);
    });
  } catch {
    // Audio playback may be blocked until user interaction
  }
}

interface SpeechRecognitionAlternativeLike {
  transcript: string;
}

interface SpeechRecognitionResultLike {
  0: SpeechRecognitionAlternativeLike;
}

interface SpeechRecognitionEventLike {
  results: ArrayLike<SpeechRecognitionResultLike>;
}

interface SpeechRecognitionLike {
  lang: string;
  interimResults: boolean;
  maxAlternatives: number;
  onresult: ((ev: SpeechRecognitionEventLike) => void) | null;
  onerror: (() => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

export default function App() {
  const initialStudy = useMemo(() => createInitialStudyData(), []);

  const [settings, setSettings] = useState<IslandSettings>(() => {
    const saved = readStorage<Partial<IslandSettings>>('wdi.settings.v2', {});
    const prior = String(saved.background ?? '');
    const background = prior === 'Rising Embers' ? 'Rising Embers'
      : ['Falling Stars', 'Stars', 'Matrix + Stars'].includes(prior) ? 'Falling Stars' : 'Nebula Haze';
    return {...DEFAULT_SETTINGS, ...saved, mode: "Normal", background};
  });

  const [systemDark, setSystemDark] = useState(() =>
    typeof window !== 'undefined'
      ? window.matchMedia('(prefers-color-scheme: dark)').matches
      : true,
  );

  useEffect(() => {
    const mq = window.matchMedia('(prefers-color-scheme: dark)');
    const listener = (ev: MediaQueryListEvent) => setSystemDark(ev.matches);
    mq.addEventListener('change', listener);
    return () => mq.removeEventListener('change', listener);
  }, []);

  const isDark =
    settings.themeMode === 'Dark' || (settings.themeMode === 'Auto' && systemDark);

  useEffect(() => {
    document.documentElement.classList.toggle('dark', isDark);
  }, [isDark]);

  useEffect(() => {
    writeStorage('wdi.settings.v2', settings);
  }, [settings]);

  // View stack navigation
  const [view, setView] = useState<IslandView>('Idle');
  const [viewHistory, setViewHistory] = useState<IslandView[]>([]);
  const [studyTab, setStudyTab] = useState<StudyTab>('todo');
  const [now, setNow] = useState(() => new Date());

  // Transient overlay notice (Volume, Brightness, Headset, Toast)
  const [activeNotice, setActiveNotice] = useState<ToastNotice | null>(null);
  const noticeTimerRef = useRef<number | null>(null);

  const pushNotice = useCallback(
    (kind: ToastNotice['kind'], title: string, detail: string, durationMs = 2200) => {
      if (settings.dnd && kind === 'Toast') return;
      if (noticeTimerRef.current !== null) window.clearTimeout(noticeTimerRef.current);
      const notice: ToastNotice = {
        id: `n-${Date.now()}`,
        kind,
        title,
        detail,
        createdAt: Date.now(),
        until: Date.now() + durationMs,
      };
      setActiveNotice(notice);
      noticeTimerRef.current = window.setTimeout(() => {
        setActiveNotice(null);
      }, durationMs);
    },
    [settings.dnd],
  );

  // Media playback state
  const [trackIndex, setTrackIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [position, setPosition] = useState(68);
  const [bands, setBands] = useState([0.28, 0.56, 0.72, 0.44, 0.3]);
  const [appVolume, setAppVolume] = useState(72);
  const [appMuted, setAppMuted] = useState(false);
  const [masterCh, setMasterCh] = useState({percent: 64, muted: false});
  const [brightness, setBrightness] = useState(86);
  const [headset] = useState({name: 'AirPods Pro', battery: 70, connected: true});
  const [laptopBattery, setLaptopBattery] = useState({charging: true, level: 84});

  const currentTrack = DEMO_TRACKS[trackIndex % DEMO_TRACKS.length];
  const accent = resolveAccentHex(settings.accent, isDark, currentTrack.accentHex);

  // Live clock tick
  useEffect(() => {
    const id = window.setInterval(() => setNow(new Date()), 1000);
    return () => window.clearInterval(id);
  }, []);

  // Optional Browser Battery API integration
  useEffect(() => {
    const nav = navigator as unknown as {
      getBattery?: () => Promise<{
        level: number;
        charging: boolean;
        addEventListener: (ev: string, fn: () => void) => void;
      }>;
    };
    if (!nav.getBattery) return;
    nav
      .getBattery()
      .then((bat) => {
        const update = () =>
          setLaptopBattery({
            charging: bat.charging,
            level: Math.round(bat.level * 100),
          });
        update();
        bat.addEventListener('levelchange', update);
        bat.addEventListener('chargingchange', update);
      })
      .catch(() => undefined);
  }, []);

  // Simulated track progression + 5-band visualizer
  useEffect(() => {
    if (!playing) {
      setBands([0.16, 0.22, 0.2, 0.18, 0.15]);
      return;
    }
    const intervalMs = settings.mode === 'Economy' ? 500 : 120;
    const stepSec = intervalMs / 1000;
    const id = window.setInterval(() => {
      setPosition((prev) => {
        const next = prev + stepSec;
        if (next >= currentTrack.duration) {
          setTrackIndex((idx) => (idx + 1) % DEMO_TRACKS.length);
          return 0;
        }
        return next;
      });
      setBands((prev) =>
        prev.map((v, idx) => {
          const target = 0.22 + 0.72 * Math.abs(Math.sin(Date.now() * 0.004 + idx * 1.15));
          return Math.max(0.15, Math.min(1, v * 0.45 + target * 0.55));
        }),
      );
    }, intervalMs);
    return () => window.clearInterval(id);
  }, [playing, currentTrack.duration, settings.mode]);

  // Unified Timer & Pomodoro state
  const [timerSetupMinutes, setTimerSetupMinutes] = useState(25);
  const [timerRemaining, setTimerRemaining] = useState(0);
  const [timerTotal, setTimerTotal] = useState(0);
  const [timerRunning, setTimerRunning] = useState(false);
  // Bumped on every new countdown so a restart while running gets a new deadline.
  const [timerRun, setTimerRun] = useState(0);
  const timerRemainingRef = useRef(0);
  timerRemainingRef.current = timerRemaining;
  const [timerMode, setTimerMode] = useState<'timer' | 'pomodoro'>('timer');
  const [pomodoroPhase, setPomodoroPhase] = useState<PomodoroPhase>('focus');
  const [pomodoroCount, setPomodoroCount] = useState(() =>
    readStorage<number>('wdi.pomodoroCount.v1', 2),
  );

  useEffect(() => {
    writeStorage('wdi.pomodoroCount.v1', pomodoroCount);
  }, [pomodoroCount]);


  // Weather forecast
  const [forecast, setForecast] = useState<WeatherForecast>({});
  const fetchWeather = useCallback(async (place: Place) => {
    try {
      const res = await fetch(
        `/api/weather/forecast?lat=${encodeURIComponent(place.latitude)}&lon=${encodeURIComponent(place.longitude)}`,
      );
      if (!res.ok) {
        setForecast({error: true});
        return;
      }
      const data = (await res.json()) as WeatherForecast;
      setForecast(data);
    } catch {
      setForecast({error: true});
    }
  }, []);

  useEffect(() => {
    void fetchWeather(settings.place);
  }, [settings.place, fetchWeather]);

  // Live host CPU/RAM telemetry
  const [stats, setStats] = useState<SystemStats>({
    cpuPercent: 18,
    ramPercent: 48,
    ramUsedGb: 7.7,
    ramTotalGb: 16,
    cpuCores: 8,
    historyCpu: [16, 20, 18, 22, 19, 18],
    historyRam: [47, 48, 48, 49, 48, 48],
    platform: 'win32',
    uptimeSec: 3600,
  });

  useEffect(() => {
    if (settings.mode === 'Game') return;
    let active = true;
    const loadStats = async () => {
      try {
        const res = await fetch('/api/system/stats');
        if (!res.ok) return;
        const data = (await res.json()) as SystemStats;
        if (active) setStats(data);
      } catch {
        // Ignore transient network hiccup
      }
    };
    void loadStats();
    const interval = settings.mode === 'Economy' ? 4000 : 1500;
    const id = window.setInterval(() => void loadStats(), interval);
    return () => {
      active = false;
      window.clearInterval(id);
    };
  }, [settings.mode]);

  // Student Productivity States
  const [todos, setTodos] = useState<TodoItem[]>(() =>
    readStorage('wdi.todos.v1', initialStudy.todos),
  );
  const [timetable, setTimetable] = useState<TimetableEntry[]>(() =>
    readStorage('wdi.timetable.v1', initialStudy.timetable),
  );
  const [notes, setNotes] = useState<QuickNote[]>(() =>
    readStorage('wdi.notes.v1', initialStudy.notes),
  );
  const [exams, setExams] = useState<ExamItem[]>(() =>
    readStorage('wdi.exams.v1', initialStudy.exams),
  );
  const [assignments, setAssignments] = useState<AssignmentItem[]>(() =>
    readStorage('wdi.assignments.v1', initialStudy.assignments),
  );
  const [reminders, setReminders] = useState<ReminderItem[]>(() =>
    readStorage('wdi.reminders.v1', initialStudy.reminders),
  );
  const [events, setEvents] = useState<CalendarEvent[]>(() =>
    readStorage('wdi.events.v1', initialStudy.events),
  );
  const [clipboardEntries, setClipboardEntries] = useState<ClipboardEntry[]>(() =>
    readStorage<ClipboardEntry[]>('wdi.clipboard.v1', DEFAULT_CLIPBOARD).filter((entry) => entry.pinned).slice(0, 20),
  );
  const [notifications, setNotifications] = useState<NotificationItem[]>(() =>
    readStorage('wdi.notifications.v1', DEFAULT_NOTIFICATIONS),
  );

  useEffect(() => writeStorage('wdi.todos.v1', todos), [todos]);
  useEffect(() => writeStorage('wdi.timetable.v1', timetable), [timetable]);
  useEffect(() => writeStorage('wdi.notes.v1', notes), [notes]);
  useEffect(() => writeStorage('wdi.exams.v1', exams), [exams]);
  useEffect(() => writeStorage('wdi.assignments.v1', assignments), [assignments]);
  useEffect(() => writeStorage('wdi.reminders.v1', reminders), [reminders]);
  useEffect(() => writeStorage('wdi.events.v1', events), [events]);
  useEffect(() => writeStorage('wdi.clipboard.v1', clipboardEntries.filter((entry) => entry.pinned)), [clipboardEntries]);
  useEffect(() => writeStorage('wdi.notifications.v1', notifications), [notifications]);

  // Timer tick & Pomodoro completion handler.
  // Counts down against a wall-clock deadline so throttled tabs do not drift.
  useEffect(() => {
    if (!timerRunning) return;
    const deadline = Date.now() + timerRemainingRef.current * 1000;
    const id = window.setInterval(() => {
      const left = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
      timerRemainingRef.current = left;
      setTimerRemaining(left);
      if (left > 0) return;
      window.clearInterval(id);
      setTimerRunning(false);
      if (timerMode === 'pomodoro' && pomodoroPhase === 'focus') {
        setPomodoroCount((c) => c + 1);
      }
      playSoftChime();
      setNotifications((n) => [
        {
          id: `notif-${Date.now()}`,
          app: 'Timer & Pomodoro',
          title:
            timerMode === 'timer'
              ? 'Timer finished'
              : pomodoroPhase === 'focus'
                ? 'Focus session complete'
                : 'Break timer finished',
          detail: 'Ready for your next block.',
          priority: 'high',
          read: false,
          createdAt: Date.now(),
        },
        ...n,
      ]);
      setView('Finished');
    }, 250);
    return () => window.clearInterval(id);
  }, [timerRunning, timerRun, timerMode, pomodoroPhase]);

  // Check due reminders
  const remindersRef = useRef(reminders);
  remindersRef.current = reminders;

  useEffect(() => {
    const id = window.setInterval(() => {
      const nowMs = Date.now();
      const due = remindersRef.current.filter(
        (r) => !r.fired && Date.parse(r.remindAt) <= nowMs,
      );
      if (due.length === 0) return;
      const dueIds = new Set(due.map((r) => r.id));
      setReminders((prev) => prev.map((r) => (dueIds.has(r.id) ? {...r, fired: true} : r)));
      playSoftChime();
      setNotifications((n) => [
        ...due.map((hit) => ({
          id: `notif-${nowMs}-${hit.id}`,
          app: 'Study Reminders',
          title: hit.title,
          detail: 'Scheduled reminder is due now.',
          priority: 'high' as const,
          read: false,
          createdAt: nowMs,
        })),
        ...n,
      ]);
      pushNotice('Toast', 'Reminder Due', due.map((r) => r.title).join(', '), 3400);
    }, 15_000);
    return () => window.clearInterval(id);
  }, [pushNotice]);

  // Opt-in Clipboard copy capture with secret filter
  const captureClipboard = useCallback(
    (rawText: string, source = 'Clipboard') => {
      if (!settings.clipboardConsent) return;
      if (looksSensitiveClipboardText(rawText)) {
        pushNotice('Toast', 'Clipboard Guard', 'Sensitive token skipped automatically', 2200);
        return;
      }
      const trimmed = rawText.trim().slice(0, 600);
      if (!trimmed) return;
      setClipboardEntries((prev) => {
        if (prev[0]?.text === trimmed) return prev;
        const next: ClipboardEntry = {
          id: `clip-${Date.now()}`,
          text: trimmed,
          pinned: false,
          createdAt: Date.now(),
          source,
        };
        const pinned = prev.filter((e) => e.pinned);
        const rest = prev.filter((e) => !e.pinned && e.text !== trimmed).slice(0, 19);
        return [...pinned, next, ...rest].slice(0, 20);
      });
    },
    [settings.clipboardConsent, pushNotice],
  );

  useEffect(() => {
    const onCopy = () => {
      if (!settings.clipboardConsent) return;
      const sel = window.getSelection()?.toString();
      if (sel) captureClipboard(sel, 'Selection Copy');
    };
    window.addEventListener('copy', onCopy);
    return () => window.removeEventListener('copy', onCopy);
  }, [settings.clipboardConsent, captureClipboard]);

  // Gemini AI Search state
  const [searchQuery, setSearchQuery] = useState('');
  const [aiMessages, setAiMessages] = useState<AiMessage[]>([]);
  const [aiStreamingText, setAiStreamingText] = useState('');
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState('');
  const [aiShowHistory, setAiShowHistory] = useState(false);
  const [aiHistory, setAiHistory] = useState<AiThread[]>(() =>
    readStorage<AiThread[]>('wdi.aiHistory.v1', []),
  );
  const [aiStatus, setAiStatus] = useState<AiStatus>({
    available: false,
    provider: 'gemini',
    model: 'gemini-3.5-flash-lite',
    webSearchSupported: true,
    reason: 'Checking server AI configuration…',
  });
  const aiAbortRef = useRef<AbortController | null>(null);
  const aiWebSearch = aiStatus.provider === 'gemini' && aiStatus.webSearchSupported;

  useEffect(() => writeStorage('wdi.aiHistory.v1', aiHistory), [aiHistory]);

  const refreshAiStatus = useCallback(async () => {
    try {
      const res = await fetch('/api/ai/status');
      if (!res.ok) return;
      const data = (await res.json()) as AiStatus;
      setAiStatus(data);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    void refreshAiStatus();
  }, [refreshAiStatus]);

  // Voice Recognition
  const [voiceListening, setVoiceListening] = useState(false);
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);

  const toggleVoiceInput = useCallback(() => {
    if (voiceListening) {
      recognitionRef.current?.stop();
      setVoiceListening(false);
      return;
    }
    const Ctor =
      (
        window as unknown as {
          SpeechRecognition?: new () => SpeechRecognitionLike;
          webkitSpeechRecognition?: new () => SpeechRecognitionLike;
        }
      ).SpeechRecognition ||
      (
        window as unknown as {
          webkitSpeechRecognition?: new () => SpeechRecognitionLike;
        }
      ).webkitSpeechRecognition;
    if (!Ctor) {
      pushNotice('Toast', 'Voice Input', 'Web Speech Recognition is unavailable in this browser.', 2600);
      return;
    }
    const rec = new Ctor();
    rec.lang = 'en-US';
    rec.interimResults = false;
    rec.maxAlternatives = 1;
    rec.onresult = (ev) => {
      const transcript = ev.results?.[0]?.[0]?.transcript?.trim();
      if (transcript) {
        setSearchQuery(transcript);
      }
      setVoiceListening(false);
    };
    rec.onerror = () => setVoiceListening(false);
    rec.onend = () => setVoiceListening(false);
    recognitionRef.current = rec;
    setVoiceListening(true);
    rec.start();
  }, [voiceListening, pushNotice]);

  // Navigation helpers
  const navigateTo = useCallback(
    (next: IslandView, targetStudyTab?: StudyTab) => {
      setActiveNotice(null);
      if (targetStudyTab) setStudyTab(targetStudyTab);
      setViewHistory((prev) => {
        if (next === 'Idle' || next === 'Media' || next === 'Timer') return [];
        if (view === next) return prev;
        return [...prev.slice(-8), view];
      });
      setView(next);
    },
    [view],
  );

  const collapseToRest = useCallback(() => {
    setActiveNotice(null);
    setViewHistory([]);
    if (playing) setView('Media');
    else if (timerRemaining > 0) setView('Timer');
    else setView('Idle');
  }, [playing, timerRemaining]);

  const goBack = useCallback(() => {
    setViewHistory((prev) => {
      const copy = [...prev];
      const last = copy.pop();
      if (last) {
        setView(last);
      } else {
        setView(playing ? 'Media' : timerRemaining > 0 ? 'Timer' : 'Idle');
      }
      return copy;
    });
  }, [playing, timerRemaining]);

  // Gemini submission (SSE streaming)
  const submitAiQuery = useCallback(
    async (overrideQuery?: string, overrideWebSearch?: boolean) => {
      const text = (overrideQuery ?? searchQuery).trim();
      if (!text || aiLoading) return;
      const effectiveWebSearch = overrideWebSearch ?? aiWebSearch;
      if (view !== 'AiSearch') {
        navigateTo('AiSearch');
      }
      setAiShowHistory(false);
      setAiError('');
      setSearchQuery('');

      const priorBase =
        aiMessages[aiMessages.length - 1]?.role === 'user' &&
        aiMessages[aiMessages.length - 1]?.content === text
          ? aiMessages.slice(0, -1)
          : aiMessages;

      const userMsg: AiMessage = {
        id: `u-${Date.now()}`,
        role: 'user',
        content: text,
        createdAt: Date.now(),
      };
      const priorMessages = [...priorBase, userMsg];
      setAiMessages(priorMessages);
      setAiLoading(true);
      setAiStreamingText('');

      aiAbortRef.current?.abort();
      const ctrl = new AbortController();
      aiAbortRef.current = ctrl;

      const openTasksSummary = todos
        .filter((t) => !t.done)
        .slice(0, 5)
        .map((t) => `- ${t.title} (${t.course})`)
        .join('\n');
      const contextSummary = [
        `Location: ${settings.place.name}`,
        openTasksSummary ? `Open To-Dos:\n${openTasksSummary}` : '',
        exams[0]
          ? `Next Exam: ${exams[0].subject} at ${new Date(exams[0].dateTime).toLocaleString()}`
          : '',
      ]
        .filter(Boolean)
        .join('\n');

      try {
        const res = await fetch('/api/ai/chat', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          signal: ctrl.signal,
          body: JSON.stringify({
            query: text,
            webSearch: effectiveWebSearch,
            stream: true,
            context: contextSummary,
            history: priorBase.slice(-8).map((m) => ({
              role: m.role,
              content: m.content,
            })),
          }),
        });

        if (!res.ok) {
          const payload = (await res.json().catch(() => ({}))) as {error?: string};
          throw new Error(payload.error || `Request failed (${res.status})`);
        }

        const reader = res.body?.getReader();
        if (!reader) throw new Error('Streaming not supported');
        const decoder = new TextDecoder();
        let buffer = '';
        let streamedText = '';
        let finalText = '';
        let finalSources: AiCitation[] = [];

        const processChunkBlock = (chunk: string) => {
          const lines = chunk.split('\n');
          for (const rawLine of lines) {
            const line = rawLine.trim();
            if (!line || line.startsWith(':') || !line.startsWith('data:')) continue;
            const jsonText = line.slice(5).trim();
            if (!jsonText || jsonText === '[DONE]') continue;
            const payload = JSON.parse(jsonText) as {
              type: string;
              delta?: string;
              answer?: string;
              sources?: AiCitation[];
              error?: string;
            };
            if (payload.type === 'delta') {
              streamedText += payload.delta ?? '';
              setAiStreamingText(streamedText);
            } else if (payload.type === 'done') {
              finalText = payload.answer ?? streamedText;
              finalSources = payload.sources ?? [];
            } else if (payload.type === 'error') {
              throw new Error(payload.error || 'Gemini streaming error');
            }
          }
        };

        while (true) {
          const {value, done} = await reader.read();
          if (done) {
            buffer += decoder.decode();
            break;
          }
          buffer += decoder.decode(value, {stream: true}).replace(/\r\n/g, '\n');
          const chunks = buffer.split('\n\n');
          buffer = chunks.pop() ?? '';
          for (const chunk of chunks) {
            processChunkBlock(chunk);
          }
        }
        if (buffer.trim()) {
          processChunkBlock(buffer.replace(/\r\n/g, '\n'));
        }

        const answer = (finalText || streamedText).trim();
        if (!answer) {
          throw new Error('Empty response received from Gemini.');
        }

        const assistantMsg: AiMessage = {
          id: `a-${Date.now()}`,
          role: 'assistant',
          content: answer,
          sources: finalSources,
          webSearch: effectiveWebSearch,
          createdAt: Date.now(),
        };
        const updatedMsgs = [...priorMessages, assistantMsg];
        setAiMessages(updatedMsgs);
        setAiStreamingText('');

        const firstPrompt = updatedMsgs.find((m) => m.role === 'user')?.content || text;
        const thread: AiThread = {
          id: updatedMsgs[0]?.id ?? `th-${Date.now()}`,
          query: firstPrompt,
          preview: answer.replace(/\s+/g, ' ').slice(0, 88),
          updatedAt: Date.now(),
          messages: updatedMsgs,
        };
        setAiHistory((prev) => [
          thread,
          ...prev.filter((t) => t.id !== thread.id),
        ].slice(0, 12));
      } catch (err) {
        if ((err as Error).name !== 'AbortError') {
          setAiError(err instanceof Error ? err.message : 'Unable to reach Gemini.');
        }
      } finally {
        setAiLoading(false);
      }
    },
    [
      searchQuery,
      aiLoading,
      view,
      navigateTo,
      aiMessages,
      todos,
      settings.place.name,
      exams,
      aiWebSearch,
    ],
  );

  // Next Agenda helper label for IdleBig
  const nextAgendaLabel = useMemo(() => {
    const today = now.getDay();
    const hhmm = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;
    const todayClass = timetable
      .filter((c) => c.day === today && c.endTime >= hhmm)
      .sort((a, b) => a.startTime.localeCompare(b.startTime))[0];
    if (todayClass) return `Next: ${todayClass.course} · ${todayClass.startTime}`;
    const upcomingExam = exams
      .filter((e) => Date.parse(e.dateTime) > now.getTime())
      .sort((a, b) => Date.parse(a.dateTime) - Date.parse(b.dateTime))[0];
    if (upcomingExam) return `Exam: ${upcomingExam.subject}`;
    const openCount = todos.filter((t) => !t.done).length;
    return openCount ? `${openCount} pending study tasks` : 'Study Hub · All clear';
  }, [now, timetable, exams, todos]);

  const handleStartPlainTimer = useCallback((mins: number) => {
    setTimerMode('timer');
    const secs = Math.max(60, Math.round(mins * 60));
    setTimerTotal(secs);
    setTimerRemaining(secs);
    timerRemainingRef.current = secs;
    setTimerRun((run) => run + 1);
    setTimerRunning(true);
    setView('Timer');
  }, []);

  const handleStartPomodoro = useCallback(
    (phase: PomodoroPhase, mins: number) => {
      setTimerMode('pomodoro');
      setPomodoroPhase(phase);
      setTimerSetupMinutes(mins);
      const secs = Math.max(60, Math.round(mins * 60));
      setTimerTotal(secs);
      setTimerRemaining(secs);
      timerRemainingRef.current = secs;
      setTimerRun((run) => run + 1);
      setTimerRunning(true);
      setView('Timer');
    },
    [],
  );

  const handleUseBrowserLocation = useCallback(() => {
    if (!navigator.geolocation) {
      pushNotice('Toast', 'Location', 'Geolocation unavailable in this browser.');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const place: Place = {
          id: 0,
          name: 'Current Location',
          region: `${pos.coords.latitude.toFixed(2)}, ${pos.coords.longitude.toFixed(2)}`,
          latitude: pos.coords.latitude,
          longitude: pos.coords.longitude,
        };
        setSettings((prev) => ({...prev, place}));
        setView('Weather');
      },
      () => {
        pushNotice('Toast', 'Location', 'Location permission was declined.');
      },
    );
  }, [pushNotice]);

  const handleUpdateSettings = useCallback((patch: Partial<IslandSettings>) => {
    setSettings((prev) => ({...prev, ...patch}));
  }, []);

  const handleTriggerHeadset = useCallback(
    () => pushNotice('Headset', headset.name, 'Connected · AAC Audio', 2800),
    [pushNotice, headset.name],
  );

  const handleTriggerSampleNotification = useCallback(() => {
    const item: NotificationItem = {
      id: `notif-${Date.now()}`,
      app: 'Canvas LMS',
      title: 'New Lecture Notes Posted',
      detail: 'CS 301 Week 12 slides are ready to download.',
      priority: 'normal',
      read: false,
      createdAt: Date.now(),
    };
    setNotifications((prev) => [item, ...prev]);
    pushNotice('Toast', item.title, item.detail, 2800);
  }, [pushNotice]);

  const handleTriggerVolumeHud = useCallback(
    () => pushNotice('Volume', 'Master Output', `${masterCh.percent}%`, 1800),
    [pushNotice, masterCh.percent],
  );

  const handleTriggerBrightnessHud = useCallback(
    () => pushNotice('Brightness', 'Display Brightness', `${brightness}%`, 1800),
    [pushNotice, brightness],
  );

  const handleExpandOrCollapse = useCallback(() => {
    if (view === 'Idle') navigateTo('IdleBig');
    else if (view === 'Media') navigateTo('MediaBig');
    else if (view === 'Timer') navigateTo('TimerBig');
    else collapseToRest();
  }, [view, navigateTo, collapseToRest]);

  const handleTogglePlay = useCallback(() => {
    setPlaying((p) => {
      const next = !p;
      if (next && view === 'Idle') setView('Media');
      if (!next && view === 'Media') setView('Idle');
      return next;
    });
  }, [view]);

  const handleWorkbenchNextTrack = useCallback(() => {
    setTrackIndex((i) => (i + 1) % DEMO_TRACKS.length);
    setPosition(0);
    setPlaying(true);
    if (view === 'Idle') setView('Media');
  }, [view]);

  const handleStartPomodoro25 = useCallback(
    () => handleStartPomodoro('focus', 25),
    [handleStartPomodoro],
  );

  // Simulated hardware brightness dimming overlay
  const dimmerOpacity = Math.max(0, Math.min(0.62, ((100 - brightness) / 100) * 0.72));

  return (
    <div
      className="min-h-screen w-full flex flex-col justify-between relative overflow-x-hidden transition-colors duration-200"
      style={{background: 'var(--island-canvas-bg)'}}
    >
      {/* Ambient Radial Studio Glow */}
      <div
        className="pointer-events-none fixed inset-0 z-0"
        style={{background: 'var(--island-ambient-glow)'}}
      />

      {/* Active Brightness Dimmer Simulation Layer */}
      {dimmerOpacity > 0.01 && (
        <div
          className="pointer-events-none fixed inset-0 z-40 bg-black transition-opacity duration-150"
          style={{opacity: dimmerOpacity}}
        />
      )}

      {/* Top Floating Windows Dynamic Island Container */}
      <DynamicIslandPill
        view={view}
        studyTab={studyTab}
        settings={settings}
        isDark={isDark}
        accent={accent}
        now={now}
        activeNotice={activeNotice}
        forecast={forecast}
        headset={headset}
        laptopBattery={laptopBattery}
        track={currentTrack}
        playing={playing}
        position={position}
        bands={bands}
        appVolume={appVolume}
        appMuted={appMuted}
        masterVolume={masterCh.percent}
        masterMuted={masterCh.muted}
        brightness={brightness}
        timerSetupMinutes={timerSetupMinutes}
        timerRemaining={timerRemaining}
        timerTotal={timerTotal}
        timerRunning={timerRunning}
        timerMode={timerMode}
        pomodoroPhase={pomodoroPhase}
        pomodoroCount={pomodoroCount}
        searchQuery={searchQuery}
        aiMessages={aiMessages}
        aiStreamingText={aiStreamingText}
        aiLoading={aiLoading}
        aiError={aiError}
        aiWebSearch={aiWebSearch}
        aiStatus={aiStatus}
        aiHistory={aiHistory}
        aiShowHistory={aiShowHistory}
        voiceListening={voiceListening}
        clipboardEntries={clipboardEntries}
        stats={stats}
        notifications={notifications}
        todos={todos}
        timetable={timetable}
        notes={notes}
        exams={exams}
        assignments={assignments}
        reminders={reminders}
        events={events}
        nextAgendaLabel={nextAgendaLabel}
        onNavigate={navigateTo}
        onSelectStudyTab={setStudyTab}
        onBack={goBack}
        onCollapse={collapseToRest}
        onQuickAction={(actionId) => {
          if (actionId === 'toggle-dnd') {
            setSettings((prev) => ({...prev, dnd: !prev.dnd}));
          } else if (actionId === 'start-pomodoro') {
            handleStartPomodoro('focus', 25);
          }
        }}
        onUpdateSettings={handleUpdateSettings}
        onSearchQueryChange={setSearchQuery}
        onAskAi={(q) => void submitAiQuery(q)}
        onStopAi={() => {
          aiAbortRef.current?.abort();
          setAiLoading(false);
          setAiStreamingText('');
        }}
        onRegenerateAi={(disableWeb?: boolean) => {
          const lastUser = [...aiMessages].reverse().find((m) => m.role === 'user');
          if (lastUser) {
            void submitAiQuery(lastUser.content, disableWeb ? false : undefined);
          }
        }}
        onNewAiChat={() => {
          setAiMessages([]);
          setAiStreamingText('');
          setAiError('');
          setAiShowHistory(false);
        }}
        onToggleAiHistory={() => setAiShowHistory((v) => !v)}
        onLoadAiThread={(thread) => {
          setAiMessages(thread.messages);
          setAiShowHistory(false);
          setAiError('');
        }}
        onClearAiHistory={() => setAiHistory([])}
        onRefreshAiStatus={() => void refreshAiStatus()}
        onToggleVoice={toggleVoiceInput}
        onTogglePlay={() => {
          setPlaying((p) => {
            const next = !p;
            if (next && view === 'Idle') setView('Media');
            if (!next && view === 'Media') setView('Idle');
            return next;
          });
        }}
        onPrevTrack={() => {
          setTrackIndex((i) => (i - 1 + DEMO_TRACKS.length) % DEMO_TRACKS.length);
          setPosition(0);
          setPlaying(true);
        }}
        onNextTrack={() => {
          setTrackIndex((i) => (i + 1) % DEMO_TRACKS.length);
          setPosition(0);
          setPlaying(true);
        }}
        onSeekTrack={(sec) => setPosition(sec)}
        onAppVolumeChange={(val) => {
          setAppVolume(val);
          if (val > 0 && appMuted) setAppMuted(false);
        }}
        onToggleAppMute={() => setAppMuted((m) => !m)}
        onMasterVolumeChange={(val) => {
          setMasterCh({percent: val, muted: val === 0});
          pushNotice('Volume', 'Master Output', `${val}%`, 1600);
        }}
        onToggleMasterMute={() => {
          setMasterCh((prev) => ({...prev, muted: !prev.muted}));
        }}
        onBrightnessChange={(val) => {
          setBrightness(val);
          pushNotice('Brightness', 'Display Brightness', `${val}%`, 1600);
        }}
        onTimerMinutesChange={setTimerSetupMinutes}
        onStartTimer={() => handleStartPlainTimer(timerSetupMinutes)}
        onStartPomodoroDirect={handleStartPomodoro}
        onToggleTimerPause={() => setTimerRunning((r) => !r)}
        onStopTimer={() => {
          setTimerRunning(false);
          setTimerRemaining(0);
          setTimerTotal(0);
          collapseToRest();
        }}
        onDismissFinished={collapseToRest}
        onToggleClipboardConsent={() =>
          setSettings((prev) => ({
            ...prev,
            clipboardConsent: !prev.clipboardConsent,
          }))
        }
        onPinClipboard={(id) =>
          setClipboardEntries((prev) =>
            prev.map((e) => (e.id === id ? {...e, pinned: !e.pinned} : e)),
          )
        }
        onDeleteClipboard={(id) =>
          setClipboardEntries((prev) => prev.filter((e) => e.id !== id))
        }
        onClearClipboard={() => setClipboardEntries([])}
        onCaptureClipboardText={(text) => captureClipboard(text, 'Manual')}
        onRefreshWeather={() => void fetchWeather(settings.place)}
        onSelectPlace={(place) => setSettings((prev) => ({...prev, place}))}
        onUseBrowserLocation={handleUseBrowserLocation}
        onMarkAllNotificationsRead={() =>
          setNotifications((prev) => prev.map((n) => ({...n, read: true})))
        }
        onClearNotifications={() => setNotifications([])}
        onQrDecoded={(val) =>
          pushNotice('Toast', 'QR Copied', val.slice(0, 64), 2600)
        }
        onAddTodo={(title, course, priority) =>
          setTodos((prev) => [
            {
              id: `todo-${Date.now()}`,
              title,
              course,
              priority,
              done: false,
              createdAt: Date.now(),
            },
            ...prev,
          ])
        }
        onToggleTodo={(id) =>
          setTodos((prev) =>
            prev.map((t) => (t.id === id ? {...t, done: !t.done} : t)),
          )
        }
        onEditTodo={(id, title) =>
          setTodos((prev) => prev.map((t) => (t.id === id ? {...t, title} : t)))
        }
        onDeleteTodo={(id) => setTodos((prev) => prev.filter((t) => t.id !== id))}
        onAddTimetable={(entry) =>
          setTimetable((prev) => [...prev, {id: `tt-${Date.now()}`, ...entry}])
        }
        onDeleteTimetable={(id) =>
          setTimetable((prev) => prev.filter((t) => t.id !== id))
        }
        onSaveNote={(note) => {
          if (note.id) {
            setNotes((prev) =>
              prev.map((n) =>
                n.id === note.id
                  ? {...n, title: note.title, body: note.body, updatedAt: Date.now()}
                  : n,
              ),
            );
          } else {
            setNotes((prev) => [
              {
                id: `note-${Date.now()}`,
                title: note.title,
                body: note.body,
                updatedAt: Date.now(),
              },
              ...prev,
            ]);
          }
        }}
        onDeleteNote={(id) => setNotes((prev) => prev.filter((n) => n.id !== id))}
        onAddExam={(exam) =>
          setExams((prev) => [...prev, {id: `exam-${Date.now()}`, ...exam}])
        }
        onDeleteExam={(id) => setExams((prev) => prev.filter((e) => e.id !== id))}
        onAddAssignment={(hw) =>
          setAssignments((prev) => [
            ...prev,
            {id: `hw-${Date.now()}`, ...hw, done: false},
          ])
        }
        onToggleAssignment={(id) =>
          setAssignments((prev) =>
            prev.map((a) => (a.id === id ? {...a, done: !a.done} : a)),
          )
        }
        onDeleteAssignment={(id) =>
          setAssignments((prev) => prev.filter((a) => a.id !== id))
        }
        onAddReminder={(rem) =>
          setReminders((prev) => [
            ...prev,
            {id: `rem-${Date.now()}`, ...rem, fired: false},
          ])
        }
        onDeleteReminder={(id) =>
          setReminders((prev) => prev.filter((r) => r.id !== id))
        }
        onAddEvent={(ev) =>
          setEvents((prev) => [...prev, {id: `ev-${Date.now()}`, ...ev}])
        }
        onImportEvents={(imported) =>
          setEvents((prev) => {
            const seen = new Set(prev.map((e) => `${e.title}|${e.start}`));
            const fresh = imported.filter((e) => !seen.has(`${e.title}|${e.start}`));
            return [...prev, ...fresh];
          })
        }
        onDeleteEvent={(id) => setEvents((prev) => prev.filter((e) => e.id !== id))}
      />

      {/* Interactive Desktop Workbench Panel */}
      <div className="mt-10">
        <WorkbenchShell
          view={view}
          settings={settings}
          isDark={isDark}
          accent={accent}
          playing={playing}
          onSelectView={navigateTo}
          onExpandOrCollapse={handleExpandOrCollapse}
          onUpdateSettings={handleUpdateSettings}
          onTriggerHeadset={handleTriggerHeadset}
          onTriggerSampleNotification={handleTriggerSampleNotification}
          onTriggerVolumeHud={handleTriggerVolumeHud}
          onTriggerBrightnessHud={handleTriggerBrightnessHud}
          onTogglePlay={handleTogglePlay}
          onNextTrack={handleWorkbenchNextTrack}
          onStartPomodoro25={handleStartPomodoro25}
        />
      </div>
    </div>
  );
}
