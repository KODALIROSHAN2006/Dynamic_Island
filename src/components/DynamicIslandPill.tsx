import React, {useEffect, useRef, useState} from 'react';
import {Bell, Moon, Sun, Volume2, VolumeX} from 'lucide-react';
import type {
  AiMessage,
  AiStatus,
  AiThread,
  AssignmentItem,
  CalendarEvent,
  ClipboardEntry,
  ExamItem,
  IslandSettings,
  IslandView,
  MediaTrack,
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
} from '../types/island';
import {EarbudsAnimation} from './EarbudsAnimation';
import {AiSearchScreen} from './screens/AiSearchScreen';
import {ClockScreen} from './screens/ClockScreen';
import {MediaScreen} from './screens/MediaScreen';
import {QuickControlsScreen} from './screens/QuickControlsScreen';
import {
  AiSettingsScreen,
  LookScreen,
  MainMenuScreen,
  SettingsScreen,
} from './screens/SettingsScreens';
import {StudyHubScreen} from './screens/StudyHubScreen';
import {TimerScreen} from './screens/TimerScreen';
import {
  ClipboardScreen,
  NotificationsScreen,
  PlaceScreen,
  QrScreen,
  ResourcesScreen,
  WeatherScreen,
} from './screens/UtilitiesScreens';

interface DynamicIslandPillProps {
  view: IslandView;
  studyTab: StudyTab;
  settings: IslandSettings;
  isDark: boolean;
  accent: string;
  now: Date;
  activeNotice: ToastNotice | null;
  forecast: WeatherForecast;
  headset: {name: string; battery: number; connected: boolean};
  laptopBattery: {charging: boolean; level: number};
  track: MediaTrack;
  playing: boolean;
  position: number;
  bands: number[];
  appVolume: number;
  appMuted: boolean;
  masterVolume: number;
  masterMuted: boolean;
  brightness: number;
  timerSetupMinutes: number;
  timerRemaining: number;
  timerTotal: number;
  timerRunning: boolean;
  timerMode: 'timer' | 'pomodoro';
  pomodoroPhase: PomodoroPhase;
  pomodoroCount: number;
  searchQuery: string;
  aiMessages: AiMessage[];
  aiStreamingText: string;
  aiLoading: boolean;
  aiError: string;
  aiWebSearch: boolean;
  aiStatus: AiStatus;
  aiHistory: AiThread[];
  aiShowHistory: boolean;
  voiceListening: boolean;
  clipboardEntries: ClipboardEntry[];
  stats: SystemStats;
  notifications: NotificationItem[];
  todos: TodoItem[];
  timetable: TimetableEntry[];
  notes: QuickNote[];
  exams: ExamItem[];
  assignments: AssignmentItem[];
  reminders: ReminderItem[];
  events: CalendarEvent[];
  nextAgendaLabel: string;
  // Handlers
  onNavigate: (view: IslandView, studyTab?: StudyTab) => void;
  onSelectStudyTab: (tab: StudyTab) => void;
  onBack: () => void;
  onCollapse: () => void;
  onQuickAction: (actionId: string) => void;
  onUpdateSettings: (patch: Partial<IslandSettings>) => void;
  onSearchQueryChange: (q: string) => void;
  onAskAi: (query?: string) => void;
  onStopAi: () => void;
  onRegenerateAi: (disableWeb?: boolean) => void;
  onNewAiChat: () => void;
  onToggleAiHistory: () => void;
  onLoadAiThread: (thread: AiThread) => void;
  onClearAiHistory: () => void;
  onRefreshAiStatus: () => void;
  onToggleVoice: () => void;
  onTogglePlay: () => void;
  onPrevTrack: () => void;
  onNextTrack: () => void;
  onSeekTrack: (sec: number) => void;
  onAppVolumeChange: (val: number) => void;
  onToggleAppMute: () => void;
  onMasterVolumeChange: (val: number) => void;
  onToggleMasterMute: () => void;
  onBrightnessChange: (val: number) => void;
  onTimerMinutesChange: (mins: number) => void;
  onStartTimer: () => void;
  onStartPomodoroDirect: (phase: PomodoroPhase, mins: number) => void;
  onToggleTimerPause: () => void;
  onStopTimer: () => void;
  onDismissFinished: () => void;
  onToggleClipboardConsent: () => void;
  onPinClipboard: (id: string) => void;
  onDeleteClipboard: (id: string) => void;
  onClearClipboard: () => void;
  onCaptureClipboardText: (text: string) => void;
  onRefreshWeather: () => void;
  onSelectPlace: (place: Place) => void;
  onUseBrowserLocation: () => void;
  onMarkAllNotificationsRead: () => void;
  onClearNotifications: () => void;
  onQrDecoded: (val: string) => void;
  onAddTodo: (title: string, course: string, priority: TodoItem['priority']) => void;
  onToggleTodo: (id: string) => void;
  onEditTodo: (id: string, title: string) => void;
  onDeleteTodo: (id: string) => void;
  onAddTimetable: (entry: Omit<TimetableEntry, 'id'>) => void;
  onDeleteTimetable: (id: string) => void;
  onSaveNote: (note: {id?: string; title: string; body: string}) => void;
  onDeleteNote: (id: string) => void;
  onAddExam: (exam: Omit<ExamItem, 'id'>) => void;
  onDeleteExam: (id: string) => void;
  onAddAssignment: (item: Omit<AssignmentItem, 'id' | 'done'>) => void;
  onToggleAssignment: (id: string) => void;
  onDeleteAssignment: (id: string) => void;
  onAddReminder: (item: Omit<ReminderItem, 'id' | 'fired'>) => void;
  onDeleteReminder: (id: string) => void;
  onAddEvent: (ev: Omit<CalendarEvent, 'id'>) => void;
  onImportEvents: (events: CalendarEvent[]) => void;
  onDeleteEvent: (id: string) => void;
}

const COMPACT_VIEWS = new Set<IslandView>(['Idle', 'Media', 'Timer', 'Volume', 'Brightness']);

export const DynamicIslandPill: React.FC<DynamicIslandPillProps> = (props) => {
  const {
    view,
    settings,
    isDark,
    accent,
    activeNotice,
    timerRemaining,
    aiMessages,
    aiShowHistory,
  } = props;

  const [hovered, setHovered] = useState(false);
  const [fullscreen, setFullscreen] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [viewportWidth, setViewportWidth] = useState(() =>
    typeof window !== 'undefined' ? window.innerWidth : 1280,
  );
  const longPressTimerRef = useRef<number | null>(null);
  const longPressFiredRef = useRef(false);

  useEffect(() => {
    const onResize = () => setViewportWidth(window.innerWidth);
    window.addEventListener('resize', onResize);
    return () => window.removeEventListener('resize', onResize);
  }, []);

  useEffect(() => {
    let recognizedVideo: Element | null = null;
    const sync = () => {
      const node = document.fullscreenElement;
      if (node !== recognizedVideo) recognizedVideo = null;
      const playingVideo = node instanceof HTMLVideoElement
        ? !node.paused && !node.ended
        : Array.from(node?.querySelectorAll('video') ?? []).some((video) => {
            const frame = video.getBoundingClientRect();
            return !video.paused && !video.ended &&
              frame.width >= window.innerWidth * 0.85 && frame.height >= window.innerHeight * 0.85;
          });
      if (node && playingVideo) recognizedVideo = node;
      setFullscreen(recognizedVideo !== null);
    };
    const events = ['fullscreenchange', 'playing', 'pause', 'ended'];
    sync();
    events.forEach((event) => document.addEventListener(event, sync, true));
    return () => events.forEach((event) => document.removeEventListener(event, sync, true));
  }, []);

  const effectiveView: IslandView = activeNotice
    ? activeNotice.kind === 'Volume'
      ? 'Volume'
      : activeNotice.kind === 'Brightness'
        ? 'Brightness'
        : activeNotice.kind === 'Headset'
          ? 'Headset'
          : 'Toast'
    : view;

  const getTargetWidth = (): number => {
    switch (effectiveView) {
      case 'Idle':
        return 126;
      case 'IdleBig':
        return 378;
      case 'Media':
        return timerRemaining > 0 ? 306 : 228;
      case 'MediaBig':
        return 398;
      case 'Timer':
        return 152;
      case 'TimerBig':
        return 326;
      case 'TimerSet':
        return 318;
      case 'Finished':
        return 336;
      case 'Quick':
        return 354;
      case 'Menu':
        return 318;
      case 'StudyHub':
        return 408;
      case 'AiSearch':
        return 416;
      case 'AiSettings':
        return 374;
      case 'Clipboard':
        return 428;
      case 'Weather':
        return 352;
      case 'Place':
        return 354;
      case 'Qr':
        return 320;
      case 'Resources':
        return 366;
      case 'Notifications':
        return 366;
      case 'Settings':
        return 362;
      case 'Look':
        return 366;
      case 'Volume':
      case 'Brightness':
        return 254;
      case 'Headset':
        return 326;
      case 'Toast':
        return 338;
      default:
        return 350;
    }
  };

  const getMinHeight = (): number => {
    switch (effectiveView) {
      case 'Idle':
        return 36;
      case 'Media':
      case 'Timer':
      case 'Volume':
      case 'Brightness':
        return 38;
      case 'Headset':
        return 66;
      case 'Finished':
      case 'Toast':
        return 76;
      case 'TimerBig':
        return 92;
      case 'IdleBig':
        return 184;
      case 'Quick':
        return 178;
      case 'MediaBig':
        return 262;
      case 'AiSearch':
        return aiMessages.length > 0 || aiShowHistory ? 378 : 340;
      case 'StudyHub':
        return 360;
      default:
        return 0;
    }
  };

  const isCompact = COMPACT_VIEWS.has(effectiveView);
  const logicalW = getTargetWidth();
  const minH = getMinHeight();
  const requestedScale = settings.scale / 100;
  const maxAllowedWidth = Math.max(260, viewportWidth - 24);
  const effectiveScale = Math.min(requestedScale, maxAllowedWidth / logicalW);

  const cornerRadius = isCompact ? 19 : 28;
  const reducedMotion = settings.mode === 'Economy';
  const rimShadow = dragOver
    ? `0 0 0 2px ${accent}, 0 24px 52px -12px rgba(0,0,0,0.48)`
    : settings.rim
        ? `0 0 0 1px ${accent}66, 0 0 24px -6px ${accent}48, 0 24px 52px -14px rgba(0, 0, 0, ${
            isDark ? '0.72' : '0.20'
          })`
        : `0 0 0 1px var(--island-hairline), 0 24px 52px -14px rgba(0, 0, 0, ${
            isDark ? '0.72' : '0.18'
          })`;

  const clearLongPress = () => {
    if (longPressTimerRef.current !== null) {
      window.clearTimeout(longPressTimerRef.current);
      longPressTimerRef.current = null;
    }
  };

  const handleMouseDown = (e: React.MouseEvent<HTMLDivElement>) => {
    const target = e.target as HTMLElement | null;
    if (
      target?.closest(
        'input, textarea, select, button, a, label, [contenteditable="true"], [data-allow-context="true"]',
      )
    ) {
      clearLongPress();
      return;
    }
    if (e.button === 1) {
      e.preventDefault();
      clearLongPress();
      props.onNavigate('Quick');
      return;
    }
    if (e.button !== 0) return;
    if (!['Idle', 'IdleBig', 'Media', 'MediaBig', 'Timer', 'TimerBig'].includes(view)) {
      clearLongPress();
      return;
    }
    longPressFiredRef.current = false;
    clearLongPress();
    longPressTimerRef.current = window.setTimeout(() => {
      longPressFiredRef.current = true;
      props.onNavigate('Quick');
    }, 400);
  };

  const handlePillClick = () => {
    if (longPressFiredRef.current) {
      longPressFiredRef.current = false;
      return;
    }
    if (activeNotice) {
      return;
    }
    if (view === 'Idle') {
      props.onNavigate('IdleBig');
    } else if (view === 'Media') {
      props.onNavigate('MediaBig');
    } else if (view === 'Timer') {
      props.onNavigate('TimerBig');
    } else if (view === 'IdleBig' || view === 'MediaBig' || view === 'TimerBig') {
      props.onCollapse();
    }
  };

  const renderContent = () => {
    if (effectiveView === 'Volume') {
      return (
        <div className="w-full h-full px-3.5 flex items-center gap-2.5 select-none">
          {props.masterMuted || props.masterVolume === 0 ? (
            <VolumeX className="w-4 h-4 text-[var(--island-red)] shrink-0" />
          ) : (
            <Volume2 className="w-4 h-4 shrink-0" style={{color: accent}} />
          )}
          <div className="flex-1 h-1.5 rounded-full bg-[var(--island-track)] overflow-hidden">
            <div
              className="h-full rounded-full transition-all duration-100"
              style={{
                width: `${props.masterMuted ? 0 : props.masterVolume}%`,
                backgroundColor: props.masterMuted ? 'var(--island-red)' : accent,
              }}
            />
          </div>
          <span className="tabular-display text-[12px] font-semibold text-[var(--island-text-primary)] w-9 text-right">
            {props.masterMuted ? 'Mute' : `${props.masterVolume}%`}
          </span>
        </div>
      );
    }

    if (effectiveView === 'Brightness') {
      return (
        <div className="w-full h-full px-3.5 flex items-center gap-2.5 select-none">
          <Sun className="w-4 h-4 shrink-0 text-[var(--island-orange)]" />
          <div className="flex-1 h-1.5 rounded-full bg-[var(--island-track)] overflow-hidden">
            <div
              className="h-full rounded-full transition-all duration-100"
              style={{width: `${props.brightness}%`, backgroundColor: 'var(--island-orange)'}}
            />
          </div>
          <span className="tabular-display text-[12px] font-semibold text-[var(--island-text-primary)] w-9 text-right">
            {props.brightness}%
          </span>
        </div>
      );
    }

    if (effectiveView === 'Headset' && activeNotice) {
      return (
        <div className="w-full h-full px-3.5 flex items-center justify-between gap-3 select-none">
          <div className="flex items-center gap-2.5 min-w-0">
            <EarbudsAnimation key={activeNotice.id} animate={settings.mode !== 'Economy'} size={46} />
            <div className="min-w-0">
              <div className="text-[13.5px] font-semibold text-[var(--island-text-primary)] truncate">
                {activeNotice.title}
              </div>
              <div className="text-[11.5px] font-medium text-[var(--island-toggle-on)]">
                {activeNotice.detail}
              </div>
            </div>
          </div>
          <div className="text-right shrink-0">
            <div className="tabular-display text-[17px] font-semibold text-[var(--island-toggle-on)] leading-none">
              {props.headset.battery}%
            </div>
            <div className="mt-1.5 w-7 h-2 rounded-full bg-[var(--island-track)] overflow-hidden ml-auto">
              <div
                className="h-full bg-[var(--island-toggle-on)] rounded-full"
                style={{width: `${props.headset.battery}%`}}
              />
            </div>
          </div>
        </div>
      );
    }

    if (effectiveView === 'Toast' && activeNotice) {
      return (
        <div className="w-full h-full px-3.5 py-2.5 flex items-center gap-3 select-none">
          <div
            className="w-9 h-9 rounded-[11px] flex items-center justify-center shrink-0 text-white shadow-[inset_0_1px_0_rgba(255,255,255,0.22)]"
            style={{backgroundColor: settings.dnd ? 'var(--island-indigo)' : accent}}
          >
            {settings.dnd ? <Moon className="w-4 h-4" /> : <Bell className="w-4 h-4" />}
          </div>
          <div className="min-w-0 flex-1">
            <div className="text-[13px] font-semibold text-[var(--island-text-primary)] truncate">
              {activeNotice.title}
            </div>
            <div className="text-[11.5px] text-[var(--island-text-secondary)] truncate">
              {activeNotice.detail}
            </div>
          </div>
        </div>
      );
    }

    switch (effectiveView) {
      case 'Idle':
      case 'IdleBig':
        return (
          <ClockScreen
            compact={effectiveView === 'Idle'}
            now={props.now}
            settings={settings}
            forecast={props.forecast}
            headset={props.headset}
            laptopBattery={props.laptopBattery}
            accent={accent}
            isDark={isDark}
            playing={props.playing}
            pillHovered={hovered}
            searchQuery={props.searchQuery}
            onSearchChange={props.onSearchQueryChange}
            onAskAi={(q) => props.onAskAi(q)}
            onOpenView={props.onNavigate}
            onQuickAction={props.onQuickAction}
            voiceListening={props.voiceListening}
            onToggleVoice={props.onToggleVoice}
            studyContext={{
              todos: props.todos,
              notes: props.notes,
              exams: props.exams,
              assignments: props.assignments,
              reminders: props.reminders,
              timetable: props.timetable,
              events: props.events,
              clipboard: props.clipboardEntries,
            }}
            nextAgendaLabel={props.nextAgendaLabel}
          />
        );
      case 'Media':
      case 'MediaBig':
        return (
          <MediaScreen
            mode={effectiveView === 'Media' ? 'compact' : 'expanded'}
            track={props.track}
            playing={props.playing}
            position={props.position}
            bands={props.bands}
            appVolume={props.appVolume}
            appMuted={props.appMuted}
            headsetBattery={props.headset.connected ? props.headset.battery : undefined}
            settings={settings}
            accent={accent}
            timerRemaining={props.timerRemaining}
            onTogglePlay={props.onTogglePlay}
            onPrev={props.onPrevTrack}
            onNext={props.onNextTrack}
            onSeek={props.onSeekTrack}
            onAppVolumeChange={props.onAppVolumeChange}
            onToggleAppMute={props.onToggleAppMute}
            onOpenTimerBig={() => props.onNavigate('TimerBig')}
          />
        );
      case 'Timer':
      case 'TimerBig':
      case 'TimerSet':
      case 'Finished':
        return (
          <TimerScreen
            mode={
              effectiveView === 'TimerSet'
                ? 'setup'
                : effectiveView === 'Finished'
                  ? 'finished'
                  : effectiveView === 'TimerBig'
                    ? 'expanded'
                    : 'compact'
            }
            setupMinutes={props.timerSetupMinutes}
            remainingSeconds={props.timerRemaining}
            totalSeconds={props.timerTotal}
            running={props.timerRunning}
            timerMode={props.timerMode}
            pomodoroPhase={props.pomodoroPhase}
            accent={accent}
            dnd={settings.dnd}
            onChangeMinutes={props.onTimerMinutesChange}
            onStart={props.onStartTimer}
            onStartPomodoro={() => props.onStartPomodoroDirect('focus', 25)}
            onTogglePause={props.onToggleTimerPause}
            onStop={props.onStopTimer}
            onDismissFinished={props.onDismissFinished}
            onBack={props.onBack}
          />
        );
      case 'Quick':
        return (
          <QuickControlsScreen
            playing={props.playing}
            muted={props.masterMuted}
            dnd={settings.dnd}
            brightness={props.brightness}
            volume={props.masterVolume}
            accent={accent}
            onPrev={props.onPrevTrack}
            onTogglePlay={props.onTogglePlay}
            onNext={props.onNextTrack}
            onToggleMute={props.onToggleMasterMute}
            onToggleDnd={() => props.onUpdateSettings({dnd: !settings.dnd})}
            onOpenMenu={() => props.onNavigate('Menu')}
            onBrightnessChange={props.onBrightnessChange}
            onVolumeChange={props.onMasterVolumeChange}
            onOpenView={props.onNavigate}
          />
        );
      case 'Menu':
        return (
          <MainMenuScreen
            onNavigate={(v) => props.onNavigate(v)}
            cpuPercent={props.stats.cpuPercent}
            openTodos={props.todos.filter((t) => !t.done).length}
            accent={accent}
          />
        );
      case 'StudyHub':
        return (
          <StudyHubScreen
            activeTab={props.studyTab}
            onSelectTab={props.onSelectStudyTab}
            onBack={props.onBack}
            accent={accent}
            aiAvailable={props.aiStatus.available}
            onAskAi={(prompt) => props.onAskAi(prompt)}
            todos={props.todos}
            onAddTodo={props.onAddTodo}
            onToggleTodo={props.onToggleTodo}
            onEditTodo={props.onEditTodo}
            onDeleteTodo={props.onDeleteTodo}
            pomodoroPhase={props.pomodoroPhase}
            pomodoroCount={props.pomodoroCount}
            timerRunning={props.timerRunning}
            timerRemaining={props.timerRemaining}
            onStartPomodoro={props.onStartPomodoroDirect}
            onToggleTimer={props.onToggleTimerPause}
            onStopTimer={props.onStopTimer}
            timetable={props.timetable}
            onAddTimetable={props.onAddTimetable}
            onDeleteTimetable={props.onDeleteTimetable}
            notes={props.notes}
            onSaveNote={props.onSaveNote}
            onDeleteNote={props.onDeleteNote}
            exams={props.exams}
            onAddExam={props.onAddExam}
            onDeleteExam={props.onDeleteExam}
            assignments={props.assignments}
            onAddAssignment={props.onAddAssignment}
            onToggleAssignment={props.onToggleAssignment}
            onDeleteAssignment={props.onDeleteAssignment}
            reminders={props.reminders}
            onAddReminder={props.onAddReminder}
            onDeleteReminder={props.onDeleteReminder}
            events={props.events}
            onAddEvent={props.onAddEvent}
            onImportEvents={props.onImportEvents}
            onDeleteEvent={props.onDeleteEvent}
          />
        );
      case 'AiSearch':
        return (
          <AiSearchScreen
            query={props.searchQuery}
            onQueryChange={props.onSearchQueryChange}
            messages={props.aiMessages}
            streamingText={props.aiStreamingText}
            loading={props.aiLoading}
            error={props.aiError}
            webSearch={props.aiWebSearch}
            aiStatus={props.aiStatus}
            history={props.aiHistory}
            showHistory={props.aiShowHistory}
            onToggleHistory={props.onToggleAiHistory}
            onLoadThread={props.onLoadAiThread}
            onClearHistory={props.onClearAiHistory}
            onSubmit={props.onAskAi}
            onStop={props.onStopAi}
            onRegenerate={props.onRegenerateAi}
            onNewChat={props.onNewAiChat}
            onBack={props.onBack}
            onOpenAiSettings={() => props.onNavigate('AiSettings')}
            voiceListening={props.voiceListening}
            onToggleVoice={props.onToggleVoice}
            onOpenView={props.onNavigate}
            studyContext={{
              todos: props.todos,
              notes: props.notes,
              exams: props.exams,
              assignments: props.assignments,
              reminders: props.reminders,
              timetable: props.timetable,
              events: props.events,
              clipboard: props.clipboardEntries,
            }}
          />
        );
      case 'AiSettings':
        return (
          <AiSettingsScreen
            aiStatus={props.aiStatus}
            onRefresh={props.onRefreshAiStatus}
            onBack={props.onBack}
            accent={accent}
          />
        );
      case 'Clipboard':
        return (
          <ClipboardScreen entries={props.clipboardEntries} consent={settings.clipboardConsent}
            onToggleConsent={props.onToggleClipboardConsent} onPin={props.onPinClipboard}
            onDelete={props.onDeleteClipboard} onClear={props.onClearClipboard}
            onCaptureCurrent={props.onCaptureClipboardText} onBack={props.onBack}
            onClose={() => props.onNavigate('Idle')} accent={accent} />
        );
      case 'Weather':
        return (
          <WeatherScreen
            place={settings.place}
            forecast={props.forecast}
            onRefresh={props.onRefreshWeather}
            onOpenPlace={() => props.onNavigate('Place')}
            onBack={props.onBack}
            accent={accent}
          />
        );
      case 'Place':
        return (
          <PlaceScreen
            onSelectPlace={(p) => {
              props.onSelectPlace(p);
              props.onNavigate('Weather');
            }}
            onUseBrowserLocation={props.onUseBrowserLocation}
            onBack={props.onBack}
            accent={accent}
          />
        );
      case 'Qr':
        return (
          <QrScreen onBack={props.onBack} onDecoded={props.onQrDecoded} accent={accent} />
        );
      case 'Resources':
        return (
          <ResourcesScreen
            stats={props.stats}
            mode={settings.mode}
            accent={accent}
            onBack={props.onBack}
          />
        );
      case 'Notifications':
        return (
          <NotificationsScreen
            notifications={props.notifications}
            dnd={settings.dnd}
            onToggleDnd={() => props.onUpdateSettings({dnd: !settings.dnd})}
            onMarkAllRead={props.onMarkAllNotificationsRead}
            onClearAll={props.onClearNotifications}
            onBack={props.onBack}
            accent={accent}
          />
        );
      case 'Settings':
        return (
          <SettingsScreen
            settings={settings}
            aiStatus={props.aiStatus}
            onUpdate={props.onUpdateSettings}
            onNavigate={(v) => props.onNavigate(v)}
            onBack={props.onBack}
            accent={accent}
          />
        );
      case 'Look':
        return (
          <LookScreen
            settings={settings}
            onUpdate={props.onUpdateSettings}
            onBack={props.onBack}
            accent={accent}
            isDark={isDark}
          />
        );
      default:
        return null;
    }
  };

  return (
    <div
      className="w-full flex justify-center relative z-30"
      style={{paddingTop: `${settings.gap}px`}}
    >
      <div
        className="flex justify-center origin-top"
        style={{
          transform: effectiveScale === 1 ? undefined : `scale(${effectiveScale})`,
          transition: reducedMotion
            ? 'none'
            : 'transform 190ms cubic-bezier(0.32, 0.72, 0, 1)',
        }}
      >
        <div
          role="region"
          aria-label="Windows Dynamic Island Pill"
          onMouseEnter={() => setHovered(true)}
          onMouseLeave={() => {
            setHovered(false);
            clearLongPress();
          }}
          onMouseDown={handleMouseDown}
          onMouseUp={clearLongPress}
          onClick={handlePillClick}
          onContextMenu={(e) => {
            const target = e.target as HTMLElement | null;
            if (
              target?.closest(
                'input, textarea, [contenteditable="true"], [data-allow-context="true"]',
              )
            ) {
              return;
            }
            e.preventDefault();
            props.onNavigate('Menu');
          }}
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragOver(false);
            if (e.dataTransfer.types.includes('application/x-island-owned')) return;
            const text = e.dataTransfer.getData('text/plain');
            if (text && settings.clipboardConsent) {
              props.onCaptureClipboardText(text);
              props.onNavigate('Clipboard');
            }
          }}
          className="relative overflow-hidden cursor-pointer"
          style={{
            width: `${logicalW}px`,
            minHeight: minH ? `${minH}px` : undefined,
            height: isCompact ? `${minH}px` : undefined,
            borderRadius: `${cornerRadius}px`,
            visibility: settings.fullscreenHide && fullscreen ? 'hidden' : 'visible',
            background: 'var(--island-surface-solid)',
            boxShadow: rimShadow,
            transition: reducedMotion
              ? 'none'
              : 'width 190ms cubic-bezier(0.32, 0.72, 0, 1), min-height 190ms cubic-bezier(0.32, 0.72, 0, 1), border-radius 190ms cubic-bezier(0.32, 0.72, 0, 1), opacity 190ms ease, box-shadow 190ms ease',
          }}
        >
          {/* Top 1px specular sheen */}
          <div
            className="pointer-events-none absolute top-0 left-4 right-4 h-px"
            style={{
              background:
                'linear-gradient(90deg, transparent, var(--island-specular), transparent)',
            }}
          />

          {/* Dynamic Island Privacy Sensor Dots (Voice Mic) */}
          {props.voiceListening && (
            <div className="pointer-events-none absolute top-1.5 left-1/2 -translate-x-1/2 flex items-center gap-1 z-20">
              {props.voiceListening && (
                <span className="w-1.5 h-1.5 rounded-full bg-[#FF9F0A] animate-pulse shadow-sm" />
              )}
            </div>
          )}

          <div key={effectiveView} className="w-full h-full island-content-fade">
            {renderContent()}
          </div>
        </div>
      </div>
    </div>
  );
};
