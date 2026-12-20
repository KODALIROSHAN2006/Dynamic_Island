import React, {useRef, useState} from 'react';
import {
  Bell,
  Calendar,
  Check,
  CheckSquare,
  Clock,
  Edit3,
  FileUp,
  Plus,
  Sparkles,
  StickyNote,
  Timer,
  Trash2,
} from 'lucide-react';
import {contrastInk} from '../../data/defaults';
import type {
  AssignmentItem,
  CalendarEvent,
  ExamItem,
  PomodoroPhase,
  QuickNote,
  ReminderItem,
  StudyTab,
  TimetableEntry,
  TodoItem,
} from '../../types/island';
import {parseIcsCalendar} from '../../utils/ics';
import {formatDuration} from '../../utils/lrc';
import {IslandHeader} from '../IslandPrimitives';

interface StudyHubScreenProps {
  activeTab: StudyTab;
  onSelectTab: (tab: StudyTab) => void;
  onBack: () => void;
  accent: string;
  aiAvailable: boolean;
  onAskAi: (prompt: string) => void;
  // Todos
  todos: TodoItem[];
  onAddTodo: (title: string, course: string, priority: TodoItem['priority']) => void;
  onToggleTodo: (id: string) => void;
  onEditTodo: (id: string, title: string) => void;
  onDeleteTodo: (id: string) => void;
  // Pomodoro (merged with Island Timer)
  pomodoroPhase: PomodoroPhase;
  pomodoroCount: number;
  timerRunning: boolean;
  timerRemaining: number;
  onStartPomodoro: (phase: PomodoroPhase, mins: number) => void;
  onToggleTimer: () => void;
  onStopTimer: () => void;
  // Timetable
  timetable: TimetableEntry[];
  onAddTimetable: (entry: Omit<TimetableEntry, 'id'>) => void;
  onDeleteTimetable: (id: string) => void;
  // Notes
  notes: QuickNote[];
  onSaveNote: (note: {id?: string; title: string; body: string}) => void;
  onDeleteNote: (id: string) => void;
  // Exams
  exams: ExamItem[];
  onAddExam: (exam: Omit<ExamItem, 'id'>) => void;
  onDeleteExam: (id: string) => void;
  // Assignments
  assignments: AssignmentItem[];
  onAddAssignment: (item: Omit<AssignmentItem, 'id' | 'done'>) => void;
  onToggleAssignment: (id: string) => void;
  onDeleteAssignment: (id: string) => void;
  // Reminders
  reminders: ReminderItem[];
  onAddReminder: (item: Omit<ReminderItem, 'id' | 'fired'>) => void;
  onDeleteReminder: (id: string) => void;
  // Calendar
  events: CalendarEvent[];
  onAddEvent: (ev: Omit<CalendarEvent, 'id'>) => void;
  onImportEvents: (events: CalendarEvent[]) => void;
  onDeleteEvent: (id: string) => void;
}

const TABS: Array<{id: StudyTab; label: string; icon: React.ReactNode}> = [
  {id: 'todo', label: 'To-Do', icon: <CheckSquare className="w-3 h-3" />},
  {id: 'notes', label: 'Notes', icon: <StickyNote className="w-3 h-3" />},
  {id: 'reminders', label: 'Alerts', icon: <Bell className="w-3 h-3" />},
  {id: 'calendar', label: 'Calendar', icon: <Calendar className="w-3 h-3" />},
];

const DAY_NAMES = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

function formatCountdownBadge(isoDate: string): {label: string; urgent: boolean} {
  const diffMs = Date.parse(isoDate) - Date.now();
  if (Number.isNaN(diffMs)) return {label: '--', urgent: false};
  if (diffMs <= 0) return {label: 'Due', urgent: true};
  const hours = Math.floor(diffMs / 3_600_000);
  const days = Math.floor(hours / 24);
  if (days >= 1) return {label: `${days}d ${hours % 24}h`, urgent: days <= 2};
  return {label: `${Math.max(1, hours)}h left`, urgent: true};
}

export const StudyHubScreen: React.FC<StudyHubScreenProps> = (props) => {
  const {activeTab, onSelectTab, onBack, accent, aiAvailable, onAskAi} = props;

  // Compact form states
  const [todoText, setTodoText] = useState('');
  const [calendarMode, setCalendarMode] = useState<'all' | 'events'>('all');
  const calendarTabs: StudyTab[] = ['calendar', 'timetable', 'exams'];
  const inCalendar = calendarTabs.includes(activeTab);
  const [todoFilter, setTodoFilter] = useState<'all' | 'open' | 'done'>('all');
  const finishedTodos = props.todos.filter((item) => item.done).length;
  const visibleTodos = props.todos.filter((item) => todoFilter === 'all' || item.done === (todoFilter === 'done'));
  const headings: Record<StudyTab, string> = {todo:'To Do', pomodoro:'Focus timer', timetable:'Weekly classes', notes:'Notes', exams:'Exams', assignments:'Assignments', reminders:'Reminders', calendar:'Calendar'};
  const [todoCourse, setTodoCourse] = useState('');
  const [editingTodoId, setEditingTodoId] = useState<string | null>(null);
  const [editingTodoText, setEditingTodoText] = useState('');

  const [ttCourse, setTtCourse] = useState('');
  const [ttRoom, setTtRoom] = useState('');
  const [ttDay, setTtDay] = useState(new Date().getDay());
  const [ttStart, setTtStart] = useState('09:00');
  const [ttEnd, setTtEnd] = useState('10:15');

  const [noteTitle, setNoteTitle] = useState('');
  const [noteBody, setNoteBody] = useState('');
  const [editingNoteId, setEditingNoteId] = useState<string | undefined>(undefined);

  const [examSubject, setExamSubject] = useState('');
  const [examDate, setExamDate] = useState('');
  const [examRoom, setExamRoom] = useState('');


  const [remTitle, setRemTitle] = useState('');
  const [remAt, setRemAt] = useState('');

  const [evTitle, setEvTitle] = useState('');
  const [evStart, setEvStart] = useState('');
  const [evLoc, setEvLoc] = useState('');
  const [icsFeedback, setIcsFeedback] = useState('');
  const icsInputRef = useRef<HTMLInputElement>(null);

  const handleIcsUpload = async (file: File) => {
    const raw = await file.text();
    const parsed = parseIcsCalendar(raw);
    if (parsed.length === 0) {
      setIcsFeedback('No calendar events found in file.');
      return;
    }
    props.onImportEvents(parsed);
    setIcsFeedback(`Imported ${parsed.length} event${parsed.length === 1 ? '' : 's'}.`);
    window.setTimeout(() => setIcsFeedback(''), 3000);
  };

  return (
    <div className="w-full flex flex-col select-none" onClick={(e) => e.stopPropagation()}>
      <IslandHeader
        title="Study Hub"
        onBack={onBack}
        accent={accent}
        rightSlot={
          <span className="px-2 py-0.5 rounded-full bg-[var(--island-control)] text-[11px] tabular-display font-medium text-[var(--island-text-secondary)]">
            {props.todos.filter((t) => !t.done).length} open
          </span>
        }
      />

      {/* Horizontal 8-tool Segmented Strip */}
      <div className="mx-3 mb-3 grid grid-cols-4 gap-0.5 rounded-xl border border-[var(--island-hairline)] bg-[var(--island-control)] p-1">
        {TABS.map((t) => {
          const active = t.id === 'calendar' ? inCalendar : activeTab === t.id;
          return (
            <button
              key={t.id}
              type="button"
              onClick={() => { if (t.id === 'calendar') setCalendarMode('all'); onSelectTab(t.id); }}
              className="min-w-0 px-1 py-1.5 rounded-lg text-[10.5px] font-semibold flex items-center justify-center gap-1 whitespace-nowrap focus-visible:outline focus-visible:outline-1"
              style={{
                backgroundColor: active ? 'var(--island-card)' : 'transparent',
                color: active ? accent : 'var(--island-text-secondary)',
              }}
            >
              {t.icon}
              <span className="truncate">{t.label}</span>
            </button>
          );
        })}
      </div>

      {inCalendar && <div className="mx-3 mb-2 flex gap-1" aria-label="Calendar filters">
        {([
          {label: 'All', id: 'calendar', mode: 'all'},
          {label: 'Events', id: 'calendar', mode: 'events'},
          {label: 'Classes', id: 'timetable', mode: 'all'},
          {label: 'Exams', id: 'exams', mode: 'all'},
        ] as const).map(({id, label, mode}) => {
          const active = id === activeTab && (id !== 'calendar' || mode === calendarMode);
          return <button key={label} type="button" aria-pressed={active}
            className="rounded-lg px-2.5 py-1 text-[11px]"
            style={{color: active ? accent : 'var(--island-text-secondary)', background: active ? 'var(--island-control)' : 'transparent'}}
            onClick={() => {setCalendarMode(mode); onSelectTab(id);}}>{label}</button>;
        })}
      </div>}
      <h3 className="mx-4 mb-2 text-[17px] font-semibold tracking-tight text-[var(--island-text-primary)]">
        {headings[activeTab]}
      </h3>
      {/* Active Productivity Card */}
      <div className="mx-3 mb-3 p-2.5 rounded-2xl bg-[var(--island-card)] border border-[var(--island-hairline)] max-h-[268px] overflow-y-auto island-scroll flex flex-col gap-2">
        {activeTab === 'todo' && (
          <>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (!todoText.trim()) return;
                props.onAddTodo(todoText.trim(), todoCourse.trim() || 'General', 'medium');
                setTodoText('');
                setTodoCourse('');
                if (todoFilter === 'done') setTodoFilter('all');
              }}
              className="flex items-center gap-1.5"
            >
              <input
                type="text"
                value={todoText}
                onChange={(e) => setTodoText(e.target.value)}
                placeholder="What needs doing?"
                className="flex-1 min-w-0 px-2.5 py-1.5 rounded-xl bg-[var(--island-input-bg)] border border-[var(--island-hairline)] text-[12px] text-[var(--island-text-primary)] placeholder:text-[var(--island-text-tertiary)] focus:outline-none"
              />
              <input
                type="text"
                value={todoCourse}
                onChange={(e) => setTodoCourse(e.target.value)}
                placeholder="Course"
                className="w-20 px-2 py-1.5 rounded-xl bg-[var(--island-input-bg)] border border-[var(--island-hairline)] text-[12px] text-[var(--island-text-primary)] placeholder:text-[var(--island-text-tertiary)] focus:outline-none"
              />
              <button
                type="submit"
                aria-label="Add task"
                className="w-7 h-7 rounded-full flex items-center justify-center shrink-0 transition-transform active:scale-95"
                style={{backgroundColor: accent, color: contrastInk(accent)}}
              >
                <Plus className="w-3.5 h-3.5 stroke-[2.25]" />
              </button>
            </form>

            <div className="flex items-center gap-2 text-[11px] text-[var(--island-text-secondary)]">
              <span className="shrink-0">{finishedTodos} of {props.todos.length} complete</span>
              <progress className="h-1 flex-1 overflow-hidden rounded-full" style={{accentColor: accent}}
                aria-label="Task completion" value={finishedTodos} max={Math.max(1, props.todos.length)} />
            </div>
            <div className="flex gap-1" aria-label="Filter tasks">
              {(['all', 'open', 'done'] as const).map((filter) => (
                <button type="button" key={filter} aria-pressed={todoFilter === filter}
                  onClick={() => setTodoFilter(filter)} className="rounded-lg px-3 py-1 text-[11px] capitalize"
                  style={{color: todoFilter === filter ? accent : 'var(--island-text-secondary)',
                          background: todoFilter === filter ? 'var(--island-control)' : 'transparent'}}>
                  {filter}
                </button>
              ))}
            </div>

            {visibleTodos.length === 0 ? (
              <p className="py-6 text-center text-[12px] text-[var(--island-text-secondary)]">
                {props.todos.length === 0 ? 'Add your first task above.' : 'No tasks in this view.'}
              </p>
            ) : (
              <div className="flex flex-col gap-1">
                {visibleTodos.map((item) => (
                  <div
                    key={item.id}
                    className="px-2.5 py-2 border-b border-[var(--island-hairline)] last:border-b-0 flex items-center justify-between gap-2"
                  >
                    <div className="flex items-center gap-2.5 min-w-0 flex-1">
                      <button
                        type="button"
                        onClick={() => props.onToggleTodo(item.id)}
                        aria-label="Toggle task"
                        className="w-[18px] h-[18px] rounded-full border-[1.5px] flex items-center justify-center shrink-0 transition-colors"
                        style={{
                          backgroundColor: item.done ? accent : 'transparent',
                          borderColor: item.done ? accent : 'var(--island-text-tertiary)',
                          color: item.done ? contrastInk(accent) : '#FFFFFF',
                        }}
                      >
                        {item.done && <Check className="w-2.5 h-2.5 stroke-[2.75]" />}
                      </button>
                      {editingTodoId === item.id ? (
                        <input
                          type="text"
                          value={editingTodoText}
                          onChange={(e) => setEditingTodoText(e.target.value)}
                          onBlur={() => {
                            if (editingTodoText.trim()) {
                              props.onEditTodo(item.id, editingTodoText.trim());
                            }
                            setEditingTodoId(null);
                          }}
                          onKeyDown={(e) => {
                            if (e.key === 'Enter' && editingTodoText.trim()) {
                              props.onEditTodo(item.id, editingTodoText.trim());
                              setEditingTodoId(null);
                            }
                          }}
                          autoFocus
                          className="flex-1 bg-transparent text-[12px] text-[var(--island-text-primary)] focus:outline-none border-b border-[#0A84FF]"
                        />
                      ) : (
                        <div className="min-w-0">
                          <div
                            className={`text-[12.5px] font-medium truncate ${
                              item.done
                                ? 'line-through text-[var(--island-text-tertiary)]'
                                : 'text-[var(--island-text-primary)]'
                            }`}
                          >
                            {item.title}
                          </div>
                          <div className="text-[10.5px] text-[var(--island-text-tertiary)]">
                            {item.course}
                          </div>
                        </div>
                      )}
                    </div>

                    <div className="flex items-center gap-1 shrink-0">
                      <button
                        type="button"
                        onClick={() => {
                          setEditingTodoId(item.id);
                          setEditingTodoText(item.title);
                        }}
                        aria-label="Edit task"
                        className="p-1 text-[var(--island-text-tertiary)] hover:text-[var(--island-text-primary)]"
                      >
                        <Edit3 className="w-3 h-3" />
                      </button>
                      <button
                        type="button"
                        onClick={() => props.onDeleteTodo(item.id)}
                        aria-label="Delete task"
                        className="p-1 text-[var(--island-text-tertiary)] hover:text-[var(--island-red)]"
                      >
                        <Trash2 className="w-3 h-3" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </>
        )}

        {activeTab === 'timetable' && (
          <>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (!ttCourse.trim()) return;
                props.onAddTimetable({
                  day: ttDay,
                  startTime: ttStart,
                  endTime: ttEnd,
                  course: ttCourse.trim(),
                  room: ttRoom.trim() || 'TBA',
                });
                setTtCourse('');
                setTtRoom('');
              }}
              className="grid grid-cols-12 gap-1"
            >
              <select
                value={ttDay}
                onChange={(e) => setTtDay(Number(e.target.value))}
                className="col-span-3 px-1.5 py-1 rounded-lg bg-[var(--island-input-bg)] border border-[var(--island-hairline)] text-[11px] text-[var(--island-text-primary)]"
              >
                {DAY_NAMES.map((d, idx) => (
                  <option key={d} value={idx}>
                    {d}
                  </option>
                ))}
              </select>
              <input
                type="time"
                value={ttStart}
                onChange={(e) => setTtStart(e.target.value)}
                className="col-span-4 px-1.5 py-1 rounded-lg bg-[var(--island-input-bg)] border border-[var(--island-hairline)] text-[11px] tabular-display text-[var(--island-text-primary)]"
              />
              <input
                type="time"
                value={ttEnd}
                onChange={(e) => setTtEnd(e.target.value)}
                className="col-span-5 px-1.5 py-1 rounded-lg bg-[var(--island-input-bg)] border border-[var(--island-hairline)] text-[11px] tabular-display text-[var(--island-text-primary)]"
              />
              <input
                type="text"
                value={ttCourse}
                onChange={(e) => setTtCourse(e.target.value)}
                placeholder="Course name"
                className="col-span-6 px-2 py-1 rounded-lg bg-[var(--island-input-bg)] border border-[var(--island-hairline)] text-[11.5px] text-[var(--island-text-primary)] placeholder:text-[var(--island-text-tertiary)]"
              />
              <input
                type="text"
                value={ttRoom}
                onChange={(e) => setTtRoom(e.target.value)}
                placeholder="Room"
                className="col-span-4 px-2 py-1 rounded-lg bg-[var(--island-input-bg)] border border-[var(--island-hairline)] text-[11.5px] text-[var(--island-text-primary)] placeholder:text-[var(--island-text-tertiary)]"
              />
              <button
                type="submit"
                className="col-span-2 rounded-lg flex items-center justify-center"
                style={{backgroundColor: accent, color: contrastInk(accent)}}
              >
                <Plus className="w-3.5 h-3.5" />
              </button>
            </form>

            <div className="flex flex-col gap-1">
              {props.timetable
                .slice()
                .sort((a, b) => a.day - b.day || a.startTime.localeCompare(b.startTime))
                .map((slot) => {
                  const isToday = slot.day === new Date().getDay();
                  return (
                    <div
                      key={slot.id}
                      className="px-2.5 py-2 border-b border-[var(--island-hairline)] last:border-b-0 flex items-center justify-between gap-2"
                    >
                      <div className="min-w-0">
                        <div className="text-[12px] font-semibold text-[var(--island-text-primary)] truncate">
                          {slot.course}
                        </div>
                        <div className="text-[10.5px] text-[var(--island-text-secondary)] tabular-display">
                          {isToday ? 'Today' : DAY_NAMES[slot.day]} · {slot.startTime}–{slot.endTime} ·{' '}
                          {slot.room}
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() => props.onDeleteTimetable(slot.id)}
                        className="p-1 text-[var(--island-text-tertiary)] hover:text-[var(--island-red)]"
                      >
                        <Trash2 className="w-3 h-3" />
                      </button>
                    </div>
                  );
                })}
            </div>
          </>
        )}

        {activeTab === 'notes' && (
          <>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (!noteTitle.trim() && !noteBody.trim()) return;
                props.onSaveNote({
                  id: editingNoteId,
                  title: noteTitle.trim() || 'Quick Note',
                  body: noteBody.trim(),
                });
                setEditingNoteId(undefined);
                setNoteTitle('');
                setNoteBody('');
              }}
              className="flex flex-col gap-1.5"
            >
              <input
                type="text"
                value={noteTitle}
                onChange={(e) => setNoteTitle(e.target.value)}
                placeholder="Note title..."
                className="px-2.5 py-1 rounded-lg bg-[var(--island-input-bg)] border border-[var(--island-hairline)] text-[12px] text-[var(--island-text-primary)]"
              />
              <textarea
                rows={2}
                value={noteBody}
                onChange={(e) => setNoteBody(e.target.value)}
                placeholder="Write a quick note locally..."
                className="px-2.5 py-1 rounded-lg bg-[var(--island-input-bg)] border border-[var(--island-hairline)] text-[11.5px] text-[var(--island-text-primary)] resize-none"
              />
              <div className="flex items-center justify-end gap-1.5">
                {editingNoteId && (
                  <button
                    type="button"
                    onClick={() => {
                      setEditingNoteId(undefined);
                      setNoteTitle('');
                      setNoteBody('');
                    }}
                    className="px-2.5 py-1 rounded-lg text-[11px] bg-[var(--island-control)] text-[var(--island-text-secondary)]"
                  >
                    Cancel
                  </button>
                )}
                <button
                  type="submit"
                  className="px-3 py-1 rounded-lg text-[11px] font-semibold"
                  style={{backgroundColor: accent, color: contrastInk(accent)}}
                >
                  {editingNoteId ? 'Update Note' : 'Save Note'}
                </button>
              </div>
            </form>

            <div className="flex flex-col gap-1">
              {props.notes.map((n) => (
                <div
                  key={n.id}
                  className="px-2.5 py-2 border-b border-[var(--island-hairline)] last:border-b-0 flex items-start justify-between gap-2"
                >
                  <button
                    type="button"
                    onClick={() => {
                      setEditingNoteId(n.id);
                      setNoteTitle(n.title);
                      setNoteBody(n.body);
                    }}
                    className="min-w-0 flex-1 text-left"
                  >
                    <div className="text-[12px] font-semibold text-[var(--island-text-primary)] truncate">
                      {n.title}
                    </div>
                    <div className="text-[11px] text-[var(--island-text-secondary)] line-clamp-2">
                      {n.body}
                    </div>
                  </button>
                  <div className="flex items-center gap-1 shrink-0">
                    {aiAvailable && (
                      <button
                        type="button"
                        title="Ask Gemini to summarize"
                        onClick={() =>
                          onAskAi(`Summarize and extract key flashcards from this note "${n.title}": ${n.body}`)
                        }
                        className="p-1 text-[#0A84FF] hover:opacity-80"
                      >
                        <Sparkles className="w-3 h-3" />
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => props.onDeleteNote(n.id)}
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

        {activeTab === 'exams' && (
          <>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (!examSubject.trim() || !examDate) return;
                props.onAddExam({
                  subject: examSubject.trim(),
                  dateTime: new Date(examDate).toISOString(),
                  room: examRoom.trim() || 'Exam Hall',
                });
                setExamSubject('');
                setExamDate('');
                setExamRoom('');
              }}
              className="grid grid-cols-12 gap-1"
            >
              <input
                type="text"
                value={examSubject}
                onChange={(e) => setExamSubject(e.target.value)}
                placeholder="Exam subject"
                className="col-span-5 px-2 py-1 rounded-lg bg-[var(--island-input-bg)] border border-[var(--island-hairline)] text-[11.5px] text-[var(--island-text-primary)]"
              />
              <input
                type="datetime-local"
                value={examDate}
                onChange={(e) => setExamDate(e.target.value)}
                className="col-span-5 px-1.5 py-1 rounded-lg bg-[var(--island-input-bg)] border border-[var(--island-hairline)] text-[11px] tabular-display text-[var(--island-text-primary)]"
              />
              <button
                type="submit"
                className="col-span-2 rounded-lg flex items-center justify-center"
                style={{backgroundColor: accent, color: contrastInk(accent)}}
              >
                <Plus className="w-3.5 h-3.5" />
              </button>
            </form>

            {props.exams
              .slice()
              .sort((a, b) => Date.parse(a.dateTime) - Date.parse(b.dateTime))
              .map((ex) => {
                const cd = formatCountdownBadge(ex.dateTime);
                return (
                  <div
                    key={ex.id}
                    className="px-2.5 py-2 border-b border-[var(--island-hairline)] last:border-b-0 flex items-center justify-between gap-2"
                  >
                    <div className="min-w-0">
                      <div className="text-[12px] font-semibold text-[var(--island-text-primary)] truncate">
                        {ex.subject}
                      </div>
                      <div className="text-[10.5px] text-[var(--island-text-secondary)]">
                        {new Date(ex.dateTime).toLocaleString([], {
                          month: 'short',
                          day: 'numeric',
                          hour: '2-digit',
                          minute: '2-digit',
                        })}{' '}
                        · {ex.room}
                      </div>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <span
                        className="tabular-display text-[11.5px] font-semibold"
                        style={{color: cd.urgent ? 'var(--island-red)' : accent}}
                      >
                        {cd.label}
                      </span>
                      <button
                        type="button"
                        onClick={() => props.onDeleteExam(ex.id)}
                        className="p-1 text-[var(--island-text-tertiary)] hover:text-[var(--island-red)]"
                      >
                        <Trash2 className="w-3 h-3" />
                      </button>
                    </div>
                  </div>
                );
              })}
          </>
        )}

        {activeTab === 'reminders' && (
          <>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (!remTitle.trim() || !remAt) return;
                props.onAddReminder({
                  title: remTitle.trim(),
                  remindAt: new Date(remAt).toISOString(),
                });
                setRemTitle('');
                setRemAt('');
              }}
              className="grid grid-cols-12 gap-1"
            >
              <input
                type="text"
                value={remTitle}
                onChange={(e) => setRemTitle(e.target.value)}
                placeholder="Reminder activity"
                className="col-span-5 px-2 py-1 rounded-lg bg-[var(--island-input-bg)] border border-[var(--island-hairline)] text-[11.5px] text-[var(--island-text-primary)]"
              />
              <input
                type="datetime-local"
                value={remAt}
                onChange={(e) => setRemAt(e.target.value)}
                className="col-span-5 px-1.5 py-1 rounded-lg bg-[var(--island-input-bg)] border border-[var(--island-hairline)] text-[11px] tabular-display text-[var(--island-text-primary)]"
              />
              <button
                type="submit"
                className="col-span-2 rounded-lg flex items-center justify-center"
                style={{backgroundColor: accent, color: contrastInk(accent)}}
              >
                <Plus className="w-3.5 h-3.5" />
              </button>
            </form>

            {props.reminders.map((r) => (
              <div
                key={r.id}
                className="px-2.5 py-2 border-b border-[var(--island-hairline)] last:border-b-0 flex items-center justify-between gap-2"
              >
                <div className="min-w-0">
                  <div className="text-[12px] font-medium text-[var(--island-text-primary)] truncate">
                    {r.title}
                  </div>
                  <div className="text-[10.5px] text-[var(--island-text-secondary)] tabular-display">
                    {new Date(r.remindAt).toLocaleString([], {
                      month: 'short',
                      day: 'numeric',
                      hour: '2-digit',
                      minute: '2-digit',
                    })}
                    {r.fired ? ' · Notified' : ''}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => props.onDeleteReminder(r.id)}
                  className="p-1 text-[var(--island-text-tertiary)] hover:text-[var(--island-red)]"
                >
                  <Trash2 className="w-3 h-3" />
                </button>
              </div>
            ))}
          </>
        )}

        {activeTab === 'calendar' && (
          <>
            <div className="flex items-center justify-between gap-2">
              <span className="text-[11.5px] text-[var(--island-text-secondary)]">
                Local events & .ics import
              </span>
              <input
                ref={icsInputRef}
                type="file"
                accept=".ics,text/calendar"
                className="hidden"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) void handleIcsUpload(file);
                  e.target.value = '';
                }}
              />
              <button
                type="button"
                onClick={() => icsInputRef.current?.click()}
                className="px-2.5 py-1 rounded-full bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] text-[11px] font-semibold text-[var(--island-text-primary)] flex items-center gap-1"
              >
                <FileUp className="w-3 h-3" style={{color: accent}} />
                <span>Import .ics</span>
              </button>
            </div>
            {icsFeedback && (
              <div className="text-[11px] text-[var(--island-toggle-on)] font-medium">{icsFeedback}</div>
            )}

            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (!evTitle.trim() || !evStart) return;
                const iso = new Date(evStart).toISOString();
                props.onAddEvent({
                  title: evTitle.trim(),
                  start: iso,
                  end: iso,
                  location: evLoc.trim(),
                  source: 'manual',
                });
                setEvTitle('');
                setEvStart('');
                setEvLoc('');
              }}
              className="grid grid-cols-12 gap-1"
            >
              <input
                type="text"
                value={evTitle}
                onChange={(e) => setEvTitle(e.target.value)}
                placeholder="Event title"
                className="col-span-5 px-2 py-1 rounded-lg bg-[var(--island-input-bg)] border border-[var(--island-hairline)] text-[11.5px] text-[var(--island-text-primary)]"
              />
              <input
                type="datetime-local"
                value={evStart}
                onChange={(e) => setEvStart(e.target.value)}
                className="col-span-5 px-1.5 py-1 rounded-lg bg-[var(--island-input-bg)] border border-[var(--island-hairline)] text-[11px] tabular-display text-[var(--island-text-primary)]"
              />
              <button
                type="submit"
                className="col-span-2 rounded-lg flex items-center justify-center"
                style={{backgroundColor: accent, color: contrastInk(accent)}}
              >
                <Plus className="w-3.5 h-3.5" />
              </button>
            </form>

            {calendarMode === 'all' && [...props.timetable.map((cl) => ({
              id: 'class-' + cl.id, title: cl.course,
              detail: `Class  ${DAY_NAMES[cl.day]} at ${cl.startTime}${cl.room ? '  ·  ' + cl.room : ''}`,
            })), ...props.exams.map((ex) => ({
              id: 'exam-' + ex.id, title: ex.subject,
              detail: `Exam  ${new Date(ex.dateTime).toLocaleString([], {month:'short', day:'numeric', hour:'2-digit', minute:'2-digit'})}`,
            }))].map((item) => (
              <div key={item.id} className="px-2.5 py-2 border-b border-[var(--island-hairline)]">
                <p className="text-[12px] font-semibold text-[var(--island-text-primary)]">{item.title}</p>
                <p className="text-[10.5px] text-[var(--island-text-secondary)]">{item.detail}</p>
              </div>
            ))}
            {props.events
              .slice()
              .sort((a, b) => Date.parse(a.start) - Date.parse(b.start))
              .map((ev) => (
                <div
                  key={ev.id}
                  className="px-2.5 py-2 border-b border-[var(--island-hairline)] last:border-b-0 flex items-center justify-between gap-2"
                >
                  <div className="min-w-0">
                    <div className="text-[12px] font-semibold text-[var(--island-text-primary)] truncate">
                      {ev.title}
                    </div>
                    <div className="text-[10.5px] text-[var(--island-text-secondary)]">
                      {new Date(ev.start).toLocaleString([], {
                        month: 'short',
                        day: 'numeric',
                        hour: '2-digit',
                        minute: '2-digit',
                      })}
                      {ev.location ? ` · ${ev.location}` : ''}
                      {ev.source === 'ics' ? ' · ICS' : ''}
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => props.onDeleteEvent(ev.id)}
                    className="p-1 text-[var(--island-text-tertiary)] hover:text-[var(--island-red)]"
                  >
                    <Trash2 className="w-3 h-3" />
                  </button>
                </div>
              ))}
          </>
        )}
      </div>
    </div>
  );
};
