import type {CalendarEvent} from '../types/island';

function unfoldIcsLines(raw: string): string[] {
  const normalized = raw.replace(/\r\n/g, '\n').replace(/\r/g, '\n');
  const lines = normalized.split('\n');
  const unfolded: string[] = [];
  for (const line of lines) {
    if ((line.startsWith(' ') || line.startsWith('\t')) && unfolded.length > 0) {
      unfolded[unfolded.length - 1] += line.slice(1);
    } else {
      unfolded.push(line);
    }
  }
  return unfolded;
}

function unescapeIcsText(val: string): string {
  return val
    .replace(/\\n/gi, ' ')
    .replace(/\\,/g, ',')
    .replace(/\\;/g, ';')
    .replace(/\\\\/g, '\\')
    .trim();
}

export function parseIcsDate(rawValue: string): string | null {
  const val = rawValue.trim();
  // Format: YYYYMMDD
  const dateOnly = val.match(/^(\d{4})(\d{2})(\d{2})$/);
  if (dateOnly) {
    const [, y, m, d] = dateOnly;
    return new Date(Number(y), Number(m) - 1, Number(d), 9, 0, 0).toISOString();
  }
  // Format: YYYYMMDDTHHMMSS(Z?)
  const dateTime = val.match(/^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})(Z?)$/);
  if (dateTime) {
    const [, y, m, d, hh, mm, ss, z] = dateTime;
    if (z === 'Z') {
      return new Date(
        Date.UTC(Number(y), Number(m) - 1, Number(d), Number(hh), Number(mm), Number(ss)),
      ).toISOString();
    }
    return new Date(
      Number(y),
      Number(m) - 1,
      Number(d),
      Number(hh),
      Number(mm),
      Number(ss),
    ).toISOString();
  }
  const parsed = Date.parse(val);
  return Number.isNaN(parsed) ? null : new Date(parsed).toISOString();
}

export function parseIcsCalendar(raw: string): CalendarEvent[] {
  const lines = unfoldIcsLines(raw);
  const events: CalendarEvent[] = [];
  let inEvent = false;
  let uid = '';
  let summary = '';
  let dtStart = '';
  let dtEnd = '';
  let location = '';

  const flush = () => {
    if (!summary || !dtStart) return;
    const startIso = parseIcsDate(dtStart);
    if (!startIso) return;
    const endIso = (dtEnd && parseIcsDate(dtEnd)) || startIso;
    events.push({
      id: uid ? `ics-${uid}` : `ics-${events.length}-${startIso}`,
      title: unescapeIcsText(summary),
      start: startIso,
      end: endIso,
      location: unescapeIcsText(location),
      source: 'ics',
    });
  };

  for (const line of lines) {
    const trimmed = line.trim();
    if (trimmed === 'BEGIN:VEVENT') {
      inEvent = true;
      uid = '';
      summary = '';
      dtStart = '';
      dtEnd = '';
      location = '';
      continue;
    }
    if (trimmed === 'END:VEVENT') {
      if (inEvent) flush();
      inEvent = false;
      continue;
    }
    if (!inEvent) continue;

    const colonIdx = line.indexOf(':');
    if (colonIdx === -1) continue;
    const propKey = line.slice(0, colonIdx).split(';')[0].toUpperCase();
    const propVal = line.slice(colonIdx + 1);

    if (propKey === 'UID') uid = propVal.trim();
    else if (propKey === 'SUMMARY') summary = propVal;
    else if (propKey === 'DTSTART') dtStart = propVal;
    else if (propKey === 'DTEND') dtEnd = propVal;
    else if (propKey === 'LOCATION') location = propVal;
  }

  return events.sort((a, b) => Date.parse(a.start) - Date.parse(b.start));
}
