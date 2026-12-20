import React, {useEffect, useMemo, useRef} from 'react';
import {
  ArrowUp,
  Check,
  Copy,
  ExternalLink,
  History,
  Mic,
  MicOff,
  RotateCcw,
  Search,
  Sparkles,
  Square,
  Trash2,
} from 'lucide-react';
import {contrastInk} from '../../data/defaults';
import type {
  AiMessage,
  AiStatus,
  AiThread,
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
} from '../../types/island';
import {runLocalSmartSearch} from '../../utils/smartSearch';
import {IslandHeader} from '../IslandPrimitives';

interface AiSearchScreenProps {
  query: string;
  onQueryChange: (q: string) => void;
  messages: AiMessage[];
  streamingText: string;
  loading: boolean;
  error: string;
  webSearch: boolean;
  aiStatus: AiStatus;
  history: AiThread[];
  showHistory: boolean;
  onToggleHistory: () => void;
  onLoadThread: (thread: AiThread) => void;
  onClearHistory: () => void;
  onSubmit: (overrideQuery?: string) => void;
  onStop: () => void;
  onRegenerate: (disableWeb?: boolean) => void;
  onNewChat: () => void;
  onBack: () => void;
  onOpenAiSettings: () => void;
  voiceListening: boolean;
  onToggleVoice: () => void;
  onOpenView: (view: IslandView, studyTab?: StudyTab) => void;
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
}

interface FormattedBlock {
  kind: 'heading' | 'paragraph' | 'bullet' | 'ordered' | 'code';
  text?: string;
  items?: string[];
  lang?: string;
  code?: string;
}

function parseAnswerBlocks(raw: string): FormattedBlock[] {
  const lines = raw.replace(/\r\n/g, '\n').trim().split('\n');
  const blocks: FormattedBlock[] = [];
  let i = 0;

  while (i < lines.length) {
    const trimmed = lines[i].trim();
    if (!trimmed) {
      i++;
      continue;
    }
    if (trimmed.startsWith('```')) {
      const lang = trimmed.slice(3).trim();
      const codeLines: string[] = [];
      i++;
      while (i < lines.length && !lines[i].trim().startsWith('```')) {
        codeLines.push(lines[i]);
        i++;
      }
      if (i < lines.length) i++;
      blocks.push({kind: 'code', lang: lang || 'code', code: codeLines.join('\n')});
      continue;
    }
    const hMatch = trimmed.match(/^#{1,3}\s+(.+)$/);
    if (hMatch) {
      blocks.push({kind: 'heading', text: hMatch[1].trim()});
      i++;
      continue;
    }
    if (/^[-*•]\s+/.test(trimmed)) {
      const items: string[] = [];
      while (i < lines.length && /^[-*•]\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^[-*•]\s+/, ''));
        i++;
      }
      blocks.push({kind: 'bullet', items});
      continue;
    }
    if (/^\d+[.)]\s+/.test(trimmed)) {
      const items: string[] = [];
      while (i < lines.length && /^\d+[.)]\s+/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^\d+[.)]\s+/, ''));
        i++;
      }
      blocks.push({kind: 'ordered', items});
      continue;
    }
    const para: string[] = [];
    while (
      i < lines.length &&
      lines[i].trim() &&
      !lines[i].trim().startsWith('```') &&
      !/^#{1,3}\s+/.test(lines[i].trim()) &&
      !/^[-*•]\s+/.test(lines[i].trim()) &&
      !/^\d+[.)]\s+/.test(lines[i].trim())
    ) {
      para.push(lines[i].trim());
      i++;
    }
    if (para.length) blocks.push({kind: 'paragraph', text: para.join(' ')});
  }
  return blocks;
}

function renderInlineText(text: string): React.ReactNode {
  const parts = text.split(/(`[^`]+`|\*\*[^*]+\*\*)/g);
  return parts.map((part, idx) => {
    if (part.startsWith('`') && part.endsWith('`') && part.length > 2) {
      return (
        <code
          key={idx}
          className="px-1 py-0.5 rounded bg-[var(--island-control-hover)] font-mono-num text-[11px]"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    if (part.startsWith('**') && part.endsWith('**') && part.length > 4) {
      return (
        <strong key={idx} className="font-semibold">
          {part.slice(2, -2)}
        </strong>
      );
    }
    return part;
  });
}

export const AiSearchScreen: React.FC<AiSearchScreenProps> = ({
  query,
  onQueryChange,
  messages,
  streamingText,
  loading,
  error,
  webSearch,
  aiStatus,
  history,
  showHistory,
  onToggleHistory,
  onLoadThread,
  onClearHistory,
  onSubmit,
  onStop,
  onRegenerate,
  onNewChat,
  onBack,
  onOpenAiSettings,
  voiceListening,
  onToggleVoice,
  onOpenView,
  studyContext,
}) => {
  const [copiedId, setCopiedId] = React.useState('');
  const scrollRef = useRef<HTMLDivElement>(null);

  const smartHits = useMemo(() => runLocalSmartSearch(query, studyContext), [query, studyContext]);
  const latestAssistant = useMemo(
    () => [...messages].reverse().find((m) => m.role === 'assistant'),
    [messages],
  );

  useEffect(() => {
    const el = scrollRef.current;
    if (el && !showHistory) {
      el.scrollTop = el.scrollHeight;
    }
  }, [messages, streamingText, loading, error, showHistory]);

  const handleCopy = async (text: string, id = 'latest') => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      window.setTimeout(() => setCopiedId(''), 1500);
    } catch {
      // Clipboard blocked in non-HTTPS contexts
    }
  };

  return (
    <div className="w-full flex flex-col select-none" onClick={(e) => e.stopPropagation()}>
      <IslandHeader
        title="AI Assistant"
        onBack={onBack}
        rightSlot={
          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={onOpenAiSettings}
              className="px-2.5 py-1 rounded-full text-[11px] font-medium bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] text-[var(--island-text-secondary)] flex items-center gap-1"
              title="Gemini Provider Info"
            >
              <span
                className="w-1.5 h-1.5 rounded-full"
                style={{
                  backgroundColor: aiStatus.available
                    ? 'var(--island-toggle-on)'
                    : 'var(--island-orange)',
                }}
              />
              <span>Gemini</span>
            </button>
            <button
              type="button"
              onClick={onToggleHistory}
              className="px-2.5 py-1 rounded-full text-[11px] font-semibold flex items-center gap-1 transition-colors"
              style={{
                backgroundColor: showHistory ? '#0A84FF' : 'var(--island-control)',
                color: showHistory ? '#FFFFFF' : 'var(--island-text-secondary)',
              }}
            >
              <History className="w-3 h-3" />
              <span className="tabular-display">{history.length}</span>
            </button>
          </div>
        }
      />

      {/* Apple Spotlight Input Bar */}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (query.trim() && !loading) onSubmit();
        }}
        className="px-3.5 pb-2"
      >
        <div className="flex items-center gap-1.5 pl-3 pr-1.5 py-1.5 rounded-full bg-[var(--island-input-bg)] border border-[var(--island-hairline)]">
          <Search className="w-3.5 h-3.5 text-[var(--island-text-tertiary)] shrink-0" />
          <input
            type="text"
            value={query}
            onChange={(e) => onQueryChange(e.target.value)}
            placeholder={
              messages.length > 0
                ? 'Ask a follow-up...'
                : webSearch
                  ? 'Ask Gemini with live Web Search...'
                  : 'Smart search or ask Gemini...'
            }
            className="flex-1 min-w-0 bg-transparent text-[12.5px] text-[var(--island-text-primary)] placeholder:text-[var(--island-text-tertiary)] focus:outline-none"
          />
          <button
            type="button"
            onClick={onToggleVoice}
            aria-label={voiceListening ? 'Stop voice input' : 'Voice input'}
            className={`w-6 h-6 rounded-full flex items-center justify-center shrink-0 transition-colors ${
              voiceListening
                ? 'bg-[var(--island-red)] text-white'
                : 'hover:bg-[var(--island-control-hover)] text-[var(--island-text-secondary)]'
            }`}
          >
            {voiceListening ? <MicOff className="w-3.5 h-3.5" /> : <Mic className="w-3.5 h-3.5" />}
          </button>
          {loading ? (
            <button
              type="button"
              onClick={onStop}
              aria-label="Stop"
              className="w-7 h-7 rounded-full bg-[var(--island-red)] text-white flex items-center justify-center shrink-0"
            >
              <Square className="w-3 h-3 fill-current" />
            </button>
          ) : (
            <button
              type="submit"
              disabled={!query.trim()}
              aria-label="Send"
              className="w-7 h-7 rounded-full bg-[#0A84FF] text-white flex items-center justify-center shrink-0 disabled:opacity-40 transition-transform active:scale-95"
            >
              <ArrowUp className="w-3.5 h-3.5 stroke-[2.25]" />
            </button>
          )}
        </div>

        {/* Instant Local Smart Search Matches */}
        {smartHits.length > 0 && (
          <div className="mt-1.5 flex items-center gap-1 overflow-x-auto island-scroll pb-0.5">
            {smartHits.slice(0, 3).map((hit) => (
              <button
                key={hit.id}
                type="button"
                onClick={() => {
                  if (hit.view) onOpenView(hit.view, hit.studyTab);
                  onQueryChange('');
                }}
                className="px-2.5 py-1 rounded-full bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] text-[11px] font-medium text-[var(--island-text-primary)] whitespace-nowrap shrink-0"
              >
                {hit.category}: {hit.title}
              </button>
            ))}
          </div>
        )}
      </form>

      {/* iOS Messages / Siri Conversation Card */}
      <div className="mx-3.5 rounded-2xl bg-[var(--island-card)] border border-[var(--island-hairline)] overflow-hidden">
        <div ref={scrollRef} className="p-2.5 max-h-[228px] overflow-y-auto island-scroll flex flex-col gap-2">
          {showHistory ? (
            history.length === 0 ? (
              <p className="py-10 text-center text-[12.5px] text-[var(--island-text-secondary)]">
                No recent searches yet
              </p>
            ) : (
              <div className="flex flex-col gap-1.5">
                <div className="flex items-center justify-between px-1">
                  <span className="text-[11.5px] font-medium text-[var(--island-text-tertiary)]">
                    Recent Conversations
                  </span>
                  <button
                    type="button"
                    onClick={onClearHistory}
                    className="text-[11px] font-medium text-[var(--island-red)] hover:underline flex items-center gap-1"
                  >
                    <Trash2 className="w-3 h-3" />
                    Clear
                  </button>
                </div>
                {history.map((thread) => (
                  <button
                    key={thread.id}
                    type="button"
                    onClick={() => onLoadThread(thread)}
                    className="w-full p-2 rounded-xl bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] text-left"
                  >
                    <div className="text-[12px] font-semibold text-[var(--island-text-primary)] truncate">
                      {thread.query}
                    </div>
                    <div className="text-[11px] text-[var(--island-text-tertiary)] truncate">
                      {thread.preview}
                    </div>
                  </button>
                ))}
              </div>
            )
          ) : messages.length === 0 && !loading && !error ? (
            <div className="py-7 px-3 text-center flex flex-col items-center gap-2">
              <div className="w-9 h-9 rounded-2xl bg-[#5E5CE6]/15 flex items-center justify-center">
                <Sparkles className="w-4.5 h-4.5 text-[#5E5CE6]" />
              </div>
              <div className="text-[13.5px] font-semibold text-[var(--island-text-primary)]">
                Ask Dynamic Island
              </div>
              <p className="text-[11.5px] text-[var(--island-text-secondary)] max-w-[290px]">
                {aiStatus.available
                  ? `${aiStatus.model} is ready. Ask a question or use voice input.`
                  : 'Hosted AI service is currently unavailable. Local Smart Search & Study Hub work offline.'}
              </p>
              <div className="flex flex-wrap items-center justify-center gap-1.5 mt-1">
                {[
                  'Summarize my pending study tasks',
                  'Quiz me on my next upcoming exam',
                  'Explain Dijkstra algorithm simply',
                ].map((prompt) => (
                  <button
                    key={prompt}
                    type="button"
                    onClick={() => onSubmit(prompt)}
                    className="px-2.5 py-1 rounded-full bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] text-[11px] font-medium text-[var(--island-text-secondary)] hover:text-[var(--island-text-primary)]"
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div data-allow-context="true" className="flex flex-col gap-2 select-text cursor-auto">
              {messages.map((msg) =>
                msg.role === 'user' ? (
                  <div key={msg.id} className="flex justify-end">
                    <div className="max-w-[85%] px-3 py-1.5 rounded-[16px] rounded-br-[5px] bg-[#0A84FF] text-[12px] font-medium text-white shadow-sm">
                      {msg.content}
                    </div>
                  </div>
                ) : (
                  <div
                    key={msg.id}
                    className="p-2.5 rounded-[16px] rounded-bl-[5px] bg-[var(--island-control)] border border-[var(--island-hairline)] flex flex-col gap-1.5"
                  >
                    {parseAnswerBlocks(msg.content).map((blk, idx) => {
                      if (blk.kind === 'heading') {
                        return (
                          <h4
                            key={idx}
                            className="text-[12.5px] font-semibold text-[var(--island-text-primary)]"
                          >
                            {blk.text}
                          </h4>
                        );
                      }
                      if (blk.kind === 'bullet') {
                        return (
                          <ul
                            key={idx}
                            className="list-disc pl-4 space-y-0.5 text-[12px] text-[var(--island-text-primary)]"
                          >
                            {blk.items?.map((item, j) => (
                              <li key={j}>{renderInlineText(item)}</li>
                            ))}
                          </ul>
                        );
                      }
                      if (blk.kind === 'ordered') {
                        return (
                          <ol
                            key={idx}
                            className="list-decimal pl-4 space-y-0.5 text-[12px] text-[var(--island-text-primary)]"
                          >
                            {blk.items?.map((item, j) => (
                              <li key={j}>{renderInlineText(item)}</li>
                            ))}
                          </ol>
                        );
                      }
                      if (blk.kind === 'code') {
                        return (
                          <pre
                            key={idx}
                            className="p-2 rounded-xl bg-black/20 dark:bg-black/45 border border-[var(--island-hairline)] overflow-x-auto text-[11px] font-mono-num text-[var(--island-text-primary)]"
                          >
                            <code>{blk.code}</code>
                          </pre>
                        );
                      }
                      return (
                        <p key={idx} className="text-[12px] leading-relaxed text-[var(--island-text-primary)]">
                          {renderInlineText(blk.text ?? '')}
                        </p>
                      );
                    })}

                    {msg.sources && msg.sources.length > 0 && (
                      <div className="pt-1.5 mt-1 border-t border-[var(--island-hairline)] flex flex-wrap gap-1.5">
                        {msg.sources.map((src, sIdx) => (
                          <a
                            key={sIdx}
                            href={src.url}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-[var(--island-card-solid)] text-[10.5px] text-[#0A84FF] hover:underline max-w-[175px]"
                          >
                            <ExternalLink className="w-2.5 h-2.5 shrink-0" />
                            <span className="truncate">{src.title || src.url}</span>
                          </a>
                        ))}
                      </div>
                    )}
                  </div>
                ),
              )}

              {loading && streamingText && (
                <div className="p-2.5 rounded-[16px] rounded-bl-[5px] bg-[var(--island-control)] border border-[var(--island-hairline)] flex flex-col gap-1.5">
                  {parseAnswerBlocks(streamingText).map((blk, idx) => {
                    if (blk.kind === 'heading') {
                      return (
                        <h4
                          key={idx}
                          className="text-[12.5px] font-semibold text-[var(--island-text-primary)]"
                        >
                          {blk.text}
                        </h4>
                      );
                    }
                    if (blk.kind === 'bullet') {
                      return (
                        <ul
                          key={idx}
                          className="list-disc pl-4 space-y-0.5 text-[12px] text-[var(--island-text-primary)]"
                        >
                          {blk.items?.map((item, j) => (
                            <li key={j}>{renderInlineText(item)}</li>
                          ))}
                        </ul>
                      );
                    }
                    if (blk.kind === 'ordered') {
                      return (
                        <ol
                          key={idx}
                          className="list-decimal pl-4 space-y-0.5 text-[12px] text-[var(--island-text-primary)]"
                        >
                          {blk.items?.map((item, j) => (
                            <li key={j}>{renderInlineText(item)}</li>
                          ))}
                        </ol>
                      );
                    }
                    if (blk.kind === 'code') {
                      return (
                        <pre
                          key={idx}
                          className="p-2 rounded-xl bg-black/20 dark:bg-black/45 border border-[var(--island-hairline)] overflow-x-auto text-[11px] font-mono-num text-[var(--island-text-primary)]"
                        >
                          <code>{blk.code}</code>
                        </pre>
                      );
                    }
                    return (
                      <p key={idx} className="text-[12px] leading-relaxed text-[var(--island-text-primary)]">
                        {renderInlineText(blk.text ?? '')}
                      </p>
                    );
                  })}
                </div>
              )}

              {loading && !streamingText && (
                <div className="p-2.5 rounded-2xl bg-[var(--island-control)] border border-[var(--island-hairline)] flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2 text-[12px] text-[var(--island-text-secondary)]">
                    <Sparkles className="w-3.5 h-3.5 text-[#5E5CE6] animate-pulse" />
                    <span>{webSearch ? 'Searching web & thinking…' : 'Thinking…'}</span>
                  </div>
                  <button
                    type="button"
                    onClick={onStop}
                    className="text-[11px] font-semibold text-[var(--island-red)]"
                  >
                    Stop
                  </button>
                </div>
              )}

              {error && (
                <div className="p-2.5 rounded-2xl bg-[#FF453A]/10 border border-[#FF453A]/40 text-[12px] text-[var(--island-red)] flex flex-col gap-2">
                  <p>{error}</p>
                  <div className="flex flex-wrap items-center gap-1.5">
                    {webSearch && (
                      <button
                        type="button"
                        onClick={() => onRegenerate(true)}
                        className="px-2.5 py-1 rounded-full text-[11px] font-semibold"
                        style={{backgroundColor: '#0A84FF', color: contrastInk('#0A84FF')}}
                      >
                        Retry without Web
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => onRegenerate(false)}
                      className="px-2.5 py-1 rounded-full text-[11px] font-medium bg-[var(--island-control)] text-[var(--island-text-primary)]"
                    >
                      Try again
                    </button>
                    <button
                      type="button"
                      onClick={onNewChat}
                      className="px-2.5 py-1 rounded-full text-[11px] bg-[var(--island-control)] text-[var(--island-text-primary)]"
                    >
                      New chat
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Footer Action Row */}
      <div className="px-3.5 py-2.5 flex items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          {latestAssistant && (
            <button
              type="button"
              onClick={() => handleCopy(latestAssistant.content)}
              className="px-2.5 py-1 rounded-full bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] text-[11.5px] font-medium text-[var(--island-text-primary)] flex items-center gap-1"
            >
              {copiedId ? (
                <Check className="w-3 h-3 text-[var(--island-toggle-on)]" />
              ) : (
                <Copy className="w-3 h-3" />
              )}
              <span>{copiedId ? 'Copied' : 'Copy Answer'}</span>
            </button>
          )}
          {messages.length > 0 && !loading && (
            <button
              type="button"
              onClick={() => onRegenerate(false)}
              className="px-2.5 py-1 rounded-full bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] text-[11.5px] font-medium text-[var(--island-text-secondary)] flex items-center gap-1"
            >
              <RotateCcw className="w-3 h-3" />
              <span>Regenerate</span>
            </button>
          )}
          {messages.length > 0 && (
            <button
              type="button"
              onClick={onNewChat}
              className="px-2.5 py-1 rounded-full bg-[var(--island-control)] hover:bg-[var(--island-control-hover)] text-[11.5px] font-medium text-[var(--island-text-secondary)]"
            >
              New Chat
            </button>
          )}
        </div>
      </div>
    </div>
  );
};
