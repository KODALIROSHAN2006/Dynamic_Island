import type {
  AccentName,
  AssignmentItem,
  CalendarEvent,
  ClipboardEntry,
  ExamItem,
  IslandSettings,
  MediaTrack,
  NotificationItem,
  QuickNote,
  ReminderItem,
  TimetableEntry,
  TodoItem,
} from '../types/island';

export const ACCENTS: Array<{name: AccentName; darkHex: string; lightHex: string}> = [
  {name: 'Album Art', darkHex: '#519DFA', lightHex: '#007AFF'},
  {name: 'White', darkHex: '#FFFFFF', lightHex: '#111827'},
  {name: 'Red', darkHex: '#FF453A', lightHex: '#D70015'},
  {name: 'Orange', darkHex: '#FF9F0A', lightHex: '#C97A00'},
  {name: 'Yellow', darkHex: '#FFD60A', lightHex: '#CA8A04'},
  {name: 'Green', darkHex: '#30D158', lightHex: '#248A3D'},
  {name: 'Sky', darkHex: '#64D2FF', lightHex: '#0284C7'},
  {name: 'Blue', darkHex: '#0A84FF', lightHex: '#007AFF'},
  {name: 'Purple', darkHex: '#BF5AF2', lightHex: '#9333EA'},
  {name: 'Pink', darkHex: '#FF375F', lightHex: '#DB2777'},
];

export function resolveAccentHex(
  accentName: AccentName,
  isDark: boolean,
  albumArtHex?: string,
): string {
  if (accentName === 'Album Art' && albumArtHex) {
    return albumArtHex;
  }
  const found = ACCENTS.find((a) => a.name === accentName);
  if (!found) return isDark ? '#0A84FF' : '#007AFF';
  return isDark ? found.darkHex : found.lightHex;
}

export function contrastInk(hex: string): string {
  const clean = hex.replace('#', '');
  const r = parseInt(clean.slice(0, 2), 16) || 0;
  const g = parseInt(clean.slice(2, 4), 16) || 0;
  const b = parseInt(clean.slice(4, 6), 16) || 0;
  const lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
  return lum > 0.62 ? '#0B0E14' : '#FFFFFF';
}

export const DEFAULT_SETTINGS: IslandSettings = {
  themeMode: 'Auto',
  mode: 'Normal',
  scale: 100,
  gap: 12,
  accent: 'Blue',
  rim: true,
  dnd: false,
  fullscreenHide: true,
  bars: 'Bars',
  seekMode: 'Lyrics',
  seekHover: 'Magnifier',
  background: 'Nebula Haze',
  transition: 'Wave',
  clipboardConsent: true,
  clipboardPause: false,
  place: {
    id: 1253184,
    name: 'Vijayawada',
    region: 'Andhra Pradesh, India',
    latitude: 16.51,
    longitude: 80.65,
  },
};

export const DEMO_TRACKS: MediaTrack[] = [
  {
    id: 'night-drive',
    title: 'Night Drive',
    artist: 'Demo session',
    album: 'Midnight Highways',
    duration: 213,
    accentHex: '#0A84FF',
    artVariant: 'night',
    lyrics: [
      {time: 5, text: 'Engine hums beneath the amber lights'},
      {time: 22, text: 'Glass reflections tracing city lines'},
      {time: 44, text: 'Streetlights along the river'},
      {time: 68, text: 'The city rolls quietly by'},
      {time: 92, text: 'One more mile before the bridge'},
      {time: 120, text: 'Neon fades into the morning sky'},
      {time: 152, text: 'Radio static softens in the rain'},
      {time: 184, text: 'Homeward bound before the break of day'},
    ],
  },
  {
    id: 'quiet-study',
    title: 'Clear Skies Study',
    artist: 'Focus Ensemble',
    album: 'Paper & Rain',
    duration: 188,
    accentHex: '#30D158',
    artVariant: 'dawn',
    lyrics: [
      {time: 4, text: 'Turn the page while morning settles in'},
      {time: 28, text: 'Warm espresso beside open notes'},
      {time: 56, text: 'Every theorem falls cleanly in place'},
      {time: 90, text: 'Steady rhythm through the afternoon'},
      {time: 128, text: 'Distant thunder over campus roofs'},
      {time: 158, text: 'One last chapter till the evening bell'},
    ],
  },
  {
    id: 'orbital-hum',
    title: 'Orbital Hum',
    artist: 'Lumina',
    album: 'Horizon Tape',
    duration: 164,
    accentHex: '#BF5AF2',
    artVariant: 'vinyl',
    lyrics: [
      {time: 6, text: 'Drifting past the quiet atmosphere'},
      {time: 34, text: 'Solar echoes across silver wings'},
      {time: 64, text: 'Weightless cadence in the midnight dark'},
      {time: 102, text: 'Signals clear across the southern arc'},
      {time: 136, text: 'Waiting softly for the first light'},
    ],
  },
];

export const DEFAULT_NOTIFICATIONS: NotificationItem[] = [
  {
    id: 'notif-1',
    app: 'Study Hub',
    title: 'Algorithms Lab due tomorrow',
    detail: 'Submit Graph Traversal writeup before 11:59 PM.',
    priority: 'high',
    read: false,
    createdAt: Date.now() - 12 * 60_000,
  },
  {
    id: 'notif-2',
    app: 'Windows Audio',
    title: 'Buds Pro connected',
    detail: 'Battery at 70% · AAC stereo active',
    priority: 'normal',
    read: true,
    createdAt: Date.now() - 42 * 60_000,
  },
];

export const DEFAULT_CLIPBOARD: ClipboardEntry[] = [
  {
    id: 'clip-1',
    text: 'https://lrclib.net/api/search',
    pinned: true,
    createdAt: Date.now() - 25 * 60_000,
    source: 'Browser',
  },
  {
    id: 'clip-2',
    text: 'O(V log V + E) Dijkstra shortest path complexity',
    pinned: false,
    createdAt: Date.now() - 8 * 60_000,
    source: 'Quick Notes',
  },
];

export function createInitialStudyData() {
  const now = new Date();
  const addDays = (days: number, hour: number, minute = 0) => {
    const d = new Date(now);
    d.setDate(d.getDate() + days);
    d.setHours(hour, minute, 0, 0);
    return d.toISOString();
  };
  const todayDay = now.getDay();

  const todos: TodoItem[] = [
    {
      id: 'todo-1',
      title: 'Review dynamic programming recurrence notes',
      course: 'CS 301',
      priority: 'high',
      done: false,
      createdAt: Date.now() - 3600_000,
    },
    {
      id: 'todo-2',
      title: 'Upload Physics Lab 4 measurements',
      course: 'PHY 204',
      priority: 'medium',
      done: false,
      createdAt: Date.now() - 7200_000,
    },
    {
      id: 'todo-3',
      title: 'Download week 11 seminar slides',
      course: 'ENG 110',
      priority: 'low',
      done: true,
      createdAt: Date.now() - 10800_000,
    },
  ];

  const timetable: TimetableEntry[] = [
    {id: 'tt-1', day: todayDay, startTime: '09:00', endTime: '10:15', course: 'CS 301 · Algorithms', room: 'Hall B-204'},
    {id: 'tt-2', day: todayDay, startTime: '11:30', endTime: '12:45', course: 'MATH 240 · Linear Algebra', room: 'Room 108'},
    {id: 'tt-3', day: todayDay, startTime: '14:30', endTime: '16:00', course: 'PHY 204 · Optics Lab', room: 'Lab 3C'},
    {id: 'tt-4', day: (todayDay + 1) % 7, startTime: '10:00', endTime: '11:15', course: 'CS 320 · Operating Systems', room: 'Auditorium 2'},
  ];

  const notes: QuickNote[] = [
    {
      id: 'note-1',
      title: 'OS Virtual Memory Summary',
      body: 'TLB hit reduces effective access time. Page fault triggers OS trap, frame allocation, and page table update.',
      updatedAt: Date.now() - 1800_000,
    },
    {
      id: 'note-2',
      title: 'Exam Formula Sheet',
      body: 'Eigenvalues: det(A - lambda*I) = 0. Spectral theorem holds for real symmetric matrices.',
      updatedAt: Date.now() - 5400_000,
    },
  ];

  const exams: ExamItem[] = [
    {id: 'exam-1', subject: 'CS 301 Midterm Exam', dateTime: addDays(4, 9, 30), room: 'Main Exam Hall'},
    {id: 'exam-2', subject: 'MATH 240 Final Quiz', dateTime: addDays(11, 14, 0), room: 'Block C-12'},
  ];

  const assignments: AssignmentItem[] = [
    {id: 'hw-1', title: 'Graph Traversal & Shortest Path Lab', course: 'CS 301', dueDate: addDays(1, 23, 59), done: false},
    {id: 'hw-2', title: 'Fourier Optics Report', course: 'PHY 204', dueDate: addDays(3, 17, 0), done: false},
  ];

  const reminders: ReminderItem[] = [
    {id: 'rem-1', title: 'Join study group sync', remindAt: addDays(0, now.getHours() + 2, 0), fired: false},
    {id: 'rem-2', title: 'Submit lab partner preferences', remindAt: addDays(1, 10, 0), fired: false},
  ];

  const events: CalendarEvent[] = [
    {
      id: 'ev-1',
      title: 'Algorithms Office Hours',
      start: addDays(0, Math.min(22, now.getHours() + 1), 30),
      end: addDays(0, Math.min(23, now.getHours() + 2), 30),
      location: 'CS Wing 210',
      source: 'manual',
    },
    {
      id: 'ev-2',
      title: 'Campus Tech Colloquium',
      start: addDays(2, 16, 0),
      end: addDays(2, 17, 30),
      location: 'Innovation Center',
      source: 'manual',
    },
  ];

  return {todos, timetable, notes, exams, assignments, reminders, events};
}
