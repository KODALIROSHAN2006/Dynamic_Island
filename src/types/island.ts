export type ThemeMode = 'Auto' | 'Light' | 'Dark';
export type OperatingMode = 'Normal' | 'Game' | 'Economy';
export type EqualizerStyle = 'Bars' | 'Dots';
export type ProgressMode = 'Lyrics' | 'Continuous';
export type SeekHoverEffect = 'Magnifier' | 'Lift' | 'Wave';
export type PlayerBackground = 'Nebula Haze' | 'Falling Stars' | 'Rising Embers';
export type LyricTransition = 'Smooth' | 'Wave' | 'Drum';

export type AccentName =
  | 'Album Art'
  | 'White'
  | 'Red'
  | 'Orange'
  | 'Yellow'
  | 'Green'
  | 'Sky'
  | 'Blue'
  | 'Purple'
  | 'Pink';

export type IslandView =
  | 'Idle'
  | 'IdleBig'
  | 'Media'
  | 'MediaBig'
  | 'Timer'
  | 'TimerBig'
  | 'TimerSet'
  | 'Finished'
  | 'Quick'
  | 'Menu'
  | 'StudyHub'
  | 'AiSearch'
  | 'AiSettings'
  | 'Clipboard'
  | 'Weather'
  | 'Place'
  | 'Qr'
  | 'Resources'
  | 'Notifications'
  | 'Settings'
  | 'Look'
  | 'Picker'
  | 'Volume'
  | 'Brightness'
  | 'Headset'
  | 'Toast';

export type StudyTab =
  | 'todo'
  | 'pomodoro'
  | 'timetable'
  | 'notes'
  | 'exams'
  | 'assignments'
  | 'reminders'
  | 'calendar';

export interface Place {
  id: number;
  name: string;
  region: string;
  latitude: number;
  longitude: number;
}

export interface IslandSettings {
  themeMode: ThemeMode;
  mode: OperatingMode;
  scale: number;
  gap: number;
  accent: AccentName;
  rim: boolean;
  dnd: boolean;
  fullscreenHide: boolean;
  bars: EqualizerStyle;
  seekMode: ProgressMode;
  seekHover: SeekHoverEffect;
  background: PlayerBackground;
  transition: LyricTransition;
  clipboardConsent: boolean;
  clipboardPause: boolean;
  place: Place;
}

export interface LrcLine {
  time: number;
  text: string;
}

export interface MediaTrack {
  id: string;
  title: string;
  artist: string;
  album: string;
  duration: number;
  accentHex: string;
  artVariant: 'night' | 'dawn' | 'vinyl';
  lyrics: LrcLine[];
}

export interface ShelfItem {
  id: string;
  name: string;
  kind: 'file' | 'image' | 'text';
  sizeLabel: string;
  text?: string;
  previewUrl?: string;
  file?: File;
  pinned?: boolean;
  addedAt: number;
}

export interface ClipboardEntry {
  id: string;
  text: string;
  pinned: boolean;
  createdAt: number;
  source: string;
}

export interface SystemStats {
  cpuPercent: number;
  ramPercent: number;
  ramUsedGb: number;
  ramTotalGb: number;
  cpuCores: number;
  historyCpu: number[];
  historyRam: number[];
  platform: string;
  uptimeSec: number;
}

export interface WeatherForecast {
  current?: {
    temperature_2m: number;
    apparent_temperature: number;
    weather_code: number;
    wind_speed_10m: number;
    is_day: number;
  };
  hourly?: {
    time: string[];
    temperature_2m: number[];
    weather_code: number[];
    is_day: number[];
  };
  error?: boolean;
}

export interface ToastNotice {
  id: string;
  kind: 'Volume' | 'Brightness' | 'Headset' | 'Toast' | 'Notice';
  title: string;
  detail: string;
  createdAt: number;
  until: number;
}

export interface NotificationItem {
  id: string;
  app: string;
  title: string;
  detail: string;
  priority: 'normal' | 'high';
  read: boolean;
  createdAt: number;
}

export interface TodoItem {
  id: string;
  title: string;
  course: string;
  priority: 'low' | 'medium' | 'high';
  done: boolean;
  createdAt: number;
}

export type PomodoroPhase = 'focus' | 'shortBreak' | 'longBreak';

export interface TimetableEntry {
  id: string;
  day: number; // 0 = Sun ... 6 = Sat
  startTime: string; // HH:MM
  endTime: string; // HH:MM
  course: string;
  room: string;
}

export interface QuickNote {
  id: string;
  title: string;
  body: string;
  updatedAt: number;
}

export interface ExamItem {
  id: string;
  subject: string;
  dateTime: string; // ISO local datetime
  room: string;
}

export interface AssignmentItem {
  id: string;
  title: string;
  course: string;
  dueDate: string; // ISO local datetime
  done: boolean;
}

export interface ReminderItem {
  id: string;
  title: string;
  remindAt: string; // ISO local datetime
  fired: boolean;
}

export interface CalendarEvent {
  id: string;
  title: string;
  start: string; // ISO string
  end: string;
  location: string;
  source: 'manual' | 'ics';
}

export interface AiCitation {
  url: string;
  title?: string;
}

export interface AiMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  sources?: AiCitation[];
  webSearch?: boolean;
  createdAt: number;
}

export interface AiThread {
  id: string;
  query: string;
  preview: string;
  updatedAt: number;
  messages: AiMessage[];
}

export interface AiStatus {
  available: boolean;
  provider: 'gemini';
  model: string;
  webSearchSupported: boolean;
  reason?: string;
}
