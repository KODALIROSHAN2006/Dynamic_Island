import type {
  AssignmentItem,
  CalendarEvent,
  ClipboardEntry,
  ExamItem,
  IslandView,
  QuickNote,
  ReminderItem,
  StudyTab,
  TimetableEntry,
  TodoItem,
} from '../types/island';

export interface SmartSearchHit {
  id: string;
  category: 'Command' | 'Study' | 'Note' | 'Schedule' | 'Clipboard';
  title: string;
  subtitle: string;
  view?: IslandView;
  studyTab?: StudyTab;
  actionId?: string;
}

const SCREEN_COMMANDS: SmartSearchHit[] = [
  {id: 'cmd-study', category: 'Command', title: 'Open Study Hub', subtitle: 'Tasks, notes, reminders, and calendar', view: 'StudyHub', studyTab: 'todo'},
  {id: 'cmd-pomo', category: 'Command', title: 'Start Pomodoro Focus (25m)', subtitle: 'Merged Timer & Pomodoro pill', view: 'TimerSet', actionId: 'start-pomodoro'},
  {id: 'cmd-todo', category: 'Command', title: 'Student To-Do List', subtitle: 'Manage tasks inside Dynamic Island', view: 'StudyHub', studyTab: 'todo'},
  {id: 'cmd-notes', category: 'Command', title: 'Quick Notes', subtitle: 'Open local student notes', view: 'StudyHub', studyTab: 'notes'},
  {id: 'cmd-exams', category: 'Command', title: 'Exam Countdown', subtitle: 'View upcoming exam dates', view: 'StudyHub', studyTab: 'exams'},
  {id: 'cmd-timetable', category: 'Command', title: 'Class Timetable', subtitle: 'Today and weekly classes', view: 'StudyHub', studyTab: 'timetable'},
  {id: 'cmd-calendar', category: 'Command', title: 'Calendar & ICS Import', subtitle: 'Upcoming events and .ics sync', view: 'StudyHub', studyTab: 'calendar'},
  {id: 'cmd-clip', category: 'Command', title: 'Clipboard History', subtitle: 'Find copied items', view: 'Clipboard'},
  {id: 'cmd-weather', category: 'Command', title: 'Weather Forecast', subtitle: 'Hourly temperature and wind', view: 'Weather'},
  {id: 'cmd-resources', category: 'Command', title: 'System Monitor (CPU & RAM)', subtitle: 'Live telemetry rings and sparkline', view: 'Resources'},
  {id: 'cmd-quick', category: 'Command', title: 'Quick Controls', subtitle: 'Media, mute, DND, brightness, volume', view: 'Quick'},
  {id: 'cmd-dnd', category: 'Command', title: 'Toggle Do Not Disturb', subtitle: 'Silence non-urgent Island alerts', actionId: 'toggle-dnd'},
  {id: 'cmd-look', category: 'Command', title: 'Appearance & Themes', subtitle: 'Auto/Light/Dark, frost, rim accents', view: 'Look'},
];

const SECRET_CLIPBOARD_PATTERNS = [
  /AIza[0-9A-Za-z\-_]{25,}/,
  /sk-[A-Za-z0-9]{20,}/,
  /ghp_[A-Za-z0-9]{20,}/,
  /-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----/,
  /eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}/,
];

export function looksSensitiveClipboardText(text: string): boolean {
  const trimmed = text.trim();
  if (!trimmed) return true;
  if (SECRET_CLIPBOARD_PATTERNS.some((re) => re.test(trimmed))) return true;
  const lower = trimmed.toLowerCase();
  if (
    (lower.includes('password=') || lower.includes('secret=') || lower.includes('token=')) &&
    trimmed.length < 180
  ) {
    return true;
  }
  return false;
}

export function runLocalSmartSearch(
  query: string,
  state: {
    todos: TodoItem[];
    notes: QuickNote[];
    exams: ExamItem[];
    assignments: AssignmentItem[];
    reminders: ReminderItem[];
    timetable: TimetableEntry[];
    events: CalendarEvent[];
    clipboard: ClipboardEntry[];
  },
): SmartSearchHit[] {
  const q = query.trim().toLowerCase();
  if (!q) return [];
  const hits: SmartSearchHit[] = [];

  for (const cmd of SCREEN_COMMANDS) {
    if (
      cmd.title.toLowerCase().includes(q) ||
      cmd.subtitle.toLowerCase().includes(q)
    ) {
      hits.push(cmd);
    }
  }

  for (const todo of state.todos) {
    if (todo.title.toLowerCase().includes(q) || todo.course.toLowerCase().includes(q)) {
      hits.push({
        id: `todo-${todo.id}`,
        category: 'Study',
        title: todo.title,
        subtitle: `${todo.done ? 'Completed' : 'To-Do'} · ${todo.course || 'General'}`,
        view: 'StudyHub',
        studyTab: 'todo',
      });
    }
  }

  for (const note of state.notes) {
    if (note.title.toLowerCase().includes(q) || note.body.toLowerCase().includes(q)) {
      hits.push({
        id: `note-${note.id}`,
        category: 'Note',
        title: note.title,
        subtitle: note.body.slice(0, 64),
        view: 'StudyHub',
        studyTab: 'notes',
      });
    }
  }

  for (const exam of state.exams) {
    if (exam.subject.toLowerCase().includes(q) || exam.room.toLowerCase().includes(q)) {
      hits.push({
        id: `exam-${exam.id}`,
        category: 'Schedule',
        title: `Exam: ${exam.subject}`,
        subtitle: `${new Date(exam.dateTime).toLocaleDateString()} · ${exam.room}`,
        view: 'StudyHub',
        studyTab: 'exams',
      });
    }
  }


  for (const cls of state.timetable) {
    if (cls.course.toLowerCase().includes(q) || cls.room.toLowerCase().includes(q)) {
      hits.push({
        id: `cls-${cls.id}`,
        category: 'Schedule',
        title: cls.course,
        subtitle: `${cls.startTime}–${cls.endTime} · ${cls.room}`,
        view: 'StudyHub',
        studyTab: 'timetable',
      });
    }
  }

  for (const ev of state.events) {
    if (ev.title.toLowerCase().includes(q) || ev.location.toLowerCase().includes(q)) {
      hits.push({
        id: `ev-${ev.id}`,
        category: 'Schedule',
        title: ev.title,
        subtitle: `${new Date(ev.start).toLocaleString([], {month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'})}${ev.location ? ` · ${ev.location}` : ''}`,
        view: 'StudyHub',
        studyTab: 'calendar',
      });
    }
  }

  for (const rem of state.reminders) {
    if (rem.title.toLowerCase().includes(q)) {
      hits.push({
        id: `rem-${rem.id}`,
        category: 'Study',
        title: rem.title,
        subtitle: `Reminder · ${new Date(rem.remindAt).toLocaleString([], {month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'})}`,
        view: 'StudyHub',
        studyTab: 'reminders',
      });
    }
  }

  for (const clip of state.clipboard) {
    if (clip.text.toLowerCase().includes(q)) {
      hits.push({
        id: `clip-${clip.id}`,
        category: 'Clipboard',
        title: clip.text.slice(0, 56),
        subtitle: `Clipboard · ${clip.source}`,
        view: 'Clipboard',
      });
    }
  }

  return hits.slice(0, 8);
}
