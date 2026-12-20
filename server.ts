import 'dotenv/config';
import express from 'express';
import fs from 'fs';
import os from 'os';
import path from 'path';
import {fileURLToPath} from 'url';
import {GoogleGenAI} from '@google/genai';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const PORT = Number(process.env.PORT) || 3000;
const GEMINI_MODEL = process.env.GEMINI_MODEL?.trim() || 'gemini-3.5-flash-lite';
const ALLOWED_GEMINI_MODELS = new Set([
  'gemini-3.5-flash-lite',
  'gemini-4-hydrogen',
  'gemini-2.5-flash',
]);
const MAX_QUERY_CHARS = 1500;
const MAX_HISTORY_TURNS = 10;

const RATE_LIMIT_PER_MIN = Math.max(1, Number(process.env.AI_RATE_LIMIT_PER_MIN) || 20);
const RATE_LIMIT_PER_HOUR = Math.max(1, Number(process.env.AI_RATE_LIMIT_PER_HOUR) || 150);
const GLOBAL_RATE_LIMIT_PER_MIN = Math.max(10, Number(process.env.AI_GLOBAL_RATE_LIMIT_PER_MIN) || 180);
const MAX_CONCURRENT_PER_IP = Math.max(1, Number(process.env.AI_MAX_CONCURRENT_PER_IP) || 2);
const MAX_TRACKED_IPS = 5000;
const CORS_ALLOWED_ORIGINS = (process.env.CORS_ALLOWED_ORIGINS || '')
  .split(',')
  .map((s) => s.trim())
  .filter((s) => Boolean(s) && s !== '*');

interface CpuTickSnapshot {
  idle: number;
  total: number;
}

let lastCpuSnapshot: CpuTickSnapshot | null = null;
const cpuHistory: number[] = [];
const ramHistory: number[] = [];

function readCpuSnapshot(): CpuTickSnapshot {
  const cpus = os.cpus();
  let idle = 0;
  let total = 0;
  for (const cpu of cpus) {
    idle += cpu.times.idle;
    total +=
      cpu.times.user +
      cpu.times.nice +
      cpu.times.sys +
      cpu.times.idle +
      cpu.times.irq;
  }
  return {idle, total};
}

function sampleSystemStats() {
  const current = readCpuSnapshot();
  let cpuPercent = cpuHistory.length > 0 ? cpuHistory[cpuHistory.length - 1] : 18.0;
  if (lastCpuSnapshot) {
    const dTotal = current.total - lastCpuSnapshot.total;
    const dIdle = current.idle - lastCpuSnapshot.idle;
    if (dTotal > 0) {
      cpuPercent = Math.max(0, Math.min(100, (1 - dIdle / dTotal) * 100));
    }
  }
  lastCpuSnapshot = current;

  const totalBytes = os.totalmem();
  const freeBytes = os.freemem();
  const usedBytes = Math.max(0, totalBytes - freeBytes);
  const ramPercent = totalBytes > 0 ? (usedBytes / totalBytes) * 100 : 0;

  const cpuRounded = Math.round(cpuPercent * 10) / 10;
  const ramRounded = Math.round(ramPercent * 10) / 10;
  cpuHistory.push(cpuRounded);
  ramHistory.push(ramRounded);
  if (cpuHistory.length > 24) cpuHistory.shift();
  if (ramHistory.length > 24) ramHistory.shift();

  return {
    cpuPercent: cpuRounded,
    ramPercent: ramRounded,
    ramUsedGb: Math.round((usedBytes / 1024 ** 3) * 10) / 10,
    ramTotalGb: Math.round((totalBytes / 1024 ** 3) * 10) / 10,
    cpuCores: os.cpus().length || 1,
    historyCpu: [...cpuHistory],
    historyRam: [...ramHistory],
    platform: process.platform,
    uptimeSec: Math.round(os.uptime()),
  };
}

// Prime initial CPU baseline on boot
lastCpuSnapshot = readCpuSnapshot();

let cachedGeminiClient: GoogleGenAI | null = null;
let cachedGeminiApiKey = '';

function getGeminiClient(): GoogleGenAI | null {
  const apiKey = process.env.GEMINI_API_KEY?.trim();
  if (!apiKey) return null;
  if (!cachedGeminiClient || cachedGeminiApiKey !== apiKey) {
    cachedGeminiApiKey = apiKey;
    cachedGeminiClient = new GoogleGenAI({
      apiKey,
      httpOptions: {
        headers: {'User-Agent': 'aistudio-build'},
        timeout: 35_000,
      },
    });
  }
  return cachedGeminiClient;
}

interface CacheEntry<T> {
  expiresAt: number;
  value: T;
}

const weatherCache = new Map<string, CacheEntry<unknown>>();
const lyricsCache = new Map<string, CacheEntry<{syncedLyrics: string}>>();

function getCached<T>(map: Map<string, CacheEntry<T>>, key: string): T | null {
  const hit = map.get(key);
  if (!hit) return null;
  if (Date.now() > hit.expiresAt) {
    map.delete(key);
    return null;
  }
  return hit.value;
}

function setCached<T>(
  map: Map<string, CacheEntry<T>>,
  key: string,
  value: T,
  ttlMs: number,
  maxEntries = 64,
) {
  if (map.has(key)) map.delete(key);
  map.set(key, {value, expiresAt: Date.now() + ttlMs});
  while (map.size > maxEntries) {
    const oldest = map.keys().next().value;
    if (oldest !== undefined) map.delete(oldest);
    else break;
  }
}

interface ChatTurnInput {
  role: 'user' | 'assistant';
  content: string;
}

interface SourceCitation {
  url: string;
  title?: string;
}

function extractTextFromSteps(steps: unknown): string {
  if (!Array.isArray(steps)) return '';
  const parts: string[] = [];
  for (const step of steps) {
    if (!step || typeof step !== 'object') continue;
    const typedStep = step as {
      type?: string;
      content?: Array<{type?: string; text?: string}>;
    };
    if (typedStep.type === 'model_output' && Array.isArray(typedStep.content)) {
      for (const block of typedStep.content) {
        if (block?.type === 'text' && typeof block.text === 'string' && block.text) {
          parts.push(block.text);
        }
      }
    }
  }
  return parts.join('');
}

function formatGeminiError(err: unknown, webSearch: boolean): {status: number; code: string; message: string} {
  const raw = err instanceof Error ? err.message : String(err || 'Unable to reach Gemini right now.');
  const statusHint = (err as {status?: number} | null)?.status;
  if (statusHint === 429 || /\b429\b|RESOURCE_EXHAUSTED|quota/i.test(raw)) {
    return {
      status: 429,
      code: 'RATE_LIMITED',
      message: webSearch
        ? 'Google Search quota is temporarily exhausted. Retry without search or wait a moment.'
        : 'AI service rate limit reached. Please wait a moment and try again.',
    };
  }
  if (statusHint === 401 || statusHint === 403 || /\b(401|403)\b|PERMISSION_DENIED|API_KEY_INVALID/i.test(raw)) {
    return {
      status: 503,
      code: 'AI_UNAVAILABLE',
      message: 'Hosted AI service is temporarily unavailable due to a server configuration error.',
    };
  }
  if (/timeout|aborted/i.test(raw)) {
    return {
      status: 504,
      code: 'AI_TIMEOUT',
      message: 'AI assistant took too long to respond. Please try again.',
    };
  }
  return {
    status: 502,
    code: 'UPSTREAM_ERROR',
    message: 'Unable to complete the AI request right now. Please try again.',
  };
}

interface IpWindow {
  minuteHits: number[];
  hourHits: number[];
}

const ipRateMap = new Map<string, IpWindow>();
const activeIpStreams = new Map<string, number>();
let globalMinuteHits: number[] = [];

function getClientIp(req: express.Request): string {
  const rawIp = req.ip || req.socket.remoteAddress || 'unknown';
  return rawIp.replace(/^::ffff:/, '');
}

function stripUnsafeControlChars(text: string): string {
  return text.replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, '');
}

function pruneIpWindows(now: number) {
  const oneHourAgo = now - 3_600_000;
  for (const [key, win] of ipRateMap.entries()) {
    win.hourHits = win.hourHits.filter((t) => t > oneHourAgo);
    win.minuteHits = win.minuteHits.filter((t) => t > now - 60_000);
    if (win.hourHits.length === 0 && win.minuteHits.length === 0) {
      ipRateMap.delete(key);
    }
  }
  while (ipRateMap.size > MAX_TRACKED_IPS) {
    const oldest = ipRateMap.keys().next().value;
    if (oldest !== undefined) ipRateMap.delete(oldest);
    else break;
  }
}

function checkAiRateLimit(ip: string): {allowed: true} | {allowed: false; retryAfterSec: number; message: string} {
  const now = Date.now();
  const oneMinAgo = now - 60_000;
  const oneHourAgo = now - 3_600_000;

  globalMinuteHits = globalMinuteHits.filter((t) => t > oneMinAgo);
  if (globalMinuteHits.length >= GLOBAL_RATE_LIMIT_PER_MIN) {
    const retryAfterSec = Math.max(1, Math.ceil((globalMinuteHits[0] + 60_000 - now) / 1000));
    return {
      allowed: false,
      retryAfterSec,
      message: `AI service is experiencing high traffic. Please retry in ${retryAfterSec}s.`,
    };
  }

  let win = ipRateMap.get(ip);
  if (!win) {
    if (ipRateMap.size >= MAX_TRACKED_IPS) pruneIpWindows(now);
    win = {minuteHits: [], hourHits: []};
    ipRateMap.set(ip, win);
  }
  win.minuteHits = win.minuteHits.filter((t) => t > oneMinAgo);
  win.hourHits = win.hourHits.filter((t) => t > oneHourAgo);

  if (win.minuteHits.length >= RATE_LIMIT_PER_MIN) {
    const retryAfterSec = Math.max(1, Math.ceil((win.minuteHits[0] + 60_000 - now) / 1000));
    return {
      allowed: false,
      retryAfterSec,
      message: `Too many requests. Please wait ${retryAfterSec}s before asking again.`,
    };
  }
  if (win.hourHits.length >= RATE_LIMIT_PER_HOUR) {
    const retryAfterSec = Math.max(10, Math.ceil((win.hourHits[0] + 3_600_000 - now) / 1000));
    return {
      allowed: false,
      retryAfterSec,
      message: 'Hourly AI request limit reached. Please try again later.',
    };
  }

  win.minuteHits.push(now);
  win.hourHits.push(now);
  globalMinuteHits.push(now);
  return {allowed: true};
}

function extractCitationsFromSteps(steps: unknown): SourceCitation[] {
  if (!Array.isArray(steps)) return [];
  const dedup = new Map<string, SourceCitation>();
  for (const step of steps) {
    if (!step || typeof step !== 'object') continue;
    const typedStep = step as {
      type?: string;
      content?: Array<{
        type?: string;
        annotations?: Array<{type?: string; url?: string; title?: string}>;
      }>;
    };
    if (typedStep.type === 'model_output' && Array.isArray(typedStep.content)) {
      for (const block of typedStep.content) {
        if (block?.type === 'text' && Array.isArray(block.annotations)) {
          for (const ann of block.annotations) {
            if (ann?.type === 'url_citation' && typeof ann.url === 'string' && ann.url.startsWith('http')) {
              if (!dedup.has(ann.url)) {
                dedup.set(ann.url, {url: ann.url, title: ann.title});
              }
            }
          }
        }
      }
    }
  }
  return Array.from(dedup.values()).slice(0, 6);
}

function buildInputPrompt(
  query: string,
  context: string,
  history: ChatTurnInput[],
): string {
  const parts: string[] = [];
  if (context) {
    parts.push(`[Context]\n${context}`);
  }
  if (history.length > 0) {
    const turns = history
      .map((t) => `${t.role === 'user' ? 'User' : 'Assistant'}: ${t.content}`)
      .join('\n');
    parts.push(`[Recent Conversation]\n${turns}`);
  }
  parts.push(`[Current Request]\n${query}`);
  return parts.join('\n\n');
}

async function createApp() {
  const app = express();
  app.disable('x-powered-by');
  app.set('trust proxy', 1);

  app.use('/api', (req, res, next) => {
    res.setHeader('Cache-Control', 'no-store');
    const reqOrigin = typeof req.headers.origin === 'string' ? req.headers.origin : '';
    if (reqOrigin && CORS_ALLOWED_ORIGINS.includes(reqOrigin)) {
      res.setHeader('Access-Control-Allow-Origin', reqOrigin);
      res.setHeader('Vary', 'Origin');
      res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
      res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Accept');
      res.setHeader('Access-Control-Max-Age', '86400');
    }
    if (req.method === 'OPTIONS') {
      res.status(204).end();
      return;
    }
    next();
  });

  app.use('/api/ai/chat', express.json({limit: '32kb'}));
  app.use(express.json({limit: '1mb'}));

  app.use(
    (
      err: unknown,
      req: express.Request,
      res: express.Response,
      next: express.NextFunction,
    ) => {
      if (!err || typeof err !== 'object') {
        next();
        return;
      }
      const bodyErr = err as {type?: string; status?: number};
      if (bodyErr.type === 'entity.too.large') {
        res.status(413).json({
          code: 'PAYLOAD_TOO_LARGE',
          error: 'Request payload exceeds the maximum allowed size.',
        });
        return;
      }
      if (bodyErr.type === 'entity.parse.failed' || bodyErr.status === 400) {
        res.status(400).json({
          code: 'INVALID_JSON',
          error: 'Malformed JSON request body.',
        });
        return;
      }
      if (req.path.startsWith('/api')) {
        res.status(500).json({
          code: 'INTERNAL_ERROR',
          error: 'Unexpected server error.',
        });
        return;
      }
      next(err);
    },
  );

  app.get('/api/health', (_req, res) => {
    const aiConfigured = Boolean(process.env.GEMINI_API_KEY?.trim());
    res.json({
      ok: true,
      status: aiConfigured ? 'ok' : 'degraded',
      aiConfigured,
      service: 'windows-dynamic-island-backend',
      timestamp: new Date().toISOString(),
    });
  });

  app.get('/api/system/stats', (_req, res) => {
    res.json(sampleSystemStats());
  });

  app.get('/api/ai/status', (_req, res) => {
    const available = Boolean(process.env.GEMINI_API_KEY?.trim());
    res.json({
      available,
      status: available ? 'connected' : 'unconfigured',
      provider: 'gemini',
      model: GEMINI_MODEL,
      webSearchSupported: true,
      rateLimit: {
        maxPerMinute: RATE_LIMIT_PER_MIN,
        maxPerHour: RATE_LIMIT_PER_HOUR,
        maxConcurrent: MAX_CONCURRENT_PER_IP,
      },
      reason: available
        ? ''
        : 'Hosted AI service is temporarily unavailable. Non-AI features remain active.',
    });
  });

  app.post('/api/ai/chat', async (req, res) => {
    const ai = getGeminiClient();
    if (!ai) {
      res.status(503).json({
        code: 'AI_UNAVAILABLE',
        error: 'Hosted AI service is currently unavailable. Please try again later.',
      });
      return;
    }

    if (!req.body || typeof req.body !== 'object' || Array.isArray(req.body)) {
      res.status(400).json({code: 'INVALID_PAYLOAD', error: 'Invalid JSON request body.'});
      return;
    }

    const rawQuery =
      typeof req.body.query === 'string' ? stripUnsafeControlChars(req.body.query).trim() : '';
    if (!rawQuery) {
      res.status(400).json({code: 'EMPTY_QUERY', error: 'Please enter a question first.'});
      return;
    }
    if (rawQuery.length > MAX_QUERY_CHARS) {
      res.status(400).json({
        code: 'QUERY_TOO_LONG',
        error: `Query exceeds the ${MAX_QUERY_CHARS}-character limit.`,
      });
      return;
    }

    const clientIp = getClientIp(req);
    const activeCount = activeIpStreams.get(clientIp) ?? 0;
    if (activeCount >= MAX_CONCURRENT_PER_IP) {
      res.setHeader('Retry-After', '3');
      res.status(429).json({
        code: 'TOO_MANY_CONCURRENT',
        error: 'Please wait for your current AI response to finish before starting another.',
      });
      return;
    }

    const limitDecision = checkAiRateLimit(clientIp);
    if (!limitDecision.allowed) {
      res.setHeader('Retry-After', String(limitDecision.retryAfterSec));
      res.status(429).json({
        code: 'RATE_LIMITED',
        error: limitDecision.message,
      });
      return;
    }

    activeIpStreams.set(clientIp, activeCount + 1);
    let slotReleased = false;
    const releaseSlot = () => {
      if (slotReleased) return;
      slotReleased = true;
      const cur = activeIpStreams.get(clientIp) ?? 0;
      if (cur <= 1) activeIpStreams.delete(clientIp);
      else activeIpStreams.set(clientIp, cur - 1);
    };
    res.on('close', releaseSlot);
    res.on('finish', releaseSlot);

    const requestedModel =
      typeof req.body.model === 'string' && ALLOWED_GEMINI_MODELS.has(req.body.model.trim())
        ? req.body.model.trim()
        : GEMINI_MODEL;
    const webSearch = Boolean(req.body.webSearch);
    const streamRequested = Boolean(req.body.stream);
    const rawContext =
      typeof req.body.context === 'string'
        ? stripUnsafeControlChars(req.body.context).trim().slice(0, 1200)
        : '';
    const rawHistory = Array.isArray(req.body.history) ? req.body.history : [];
    const cleanHistory: ChatTurnInput[] = rawHistory
      .filter(
        (item: unknown): item is ChatTurnInput =>
          Boolean(item) &&
          typeof item === 'object' &&
          ((item as ChatTurnInput).role === 'user' || (item as ChatTurnInput).role === 'assistant') &&
          typeof (item as ChatTurnInput).content === 'string' &&
          stripUnsafeControlChars((item as ChatTurnInput).content).trim().length > 0,
      )
      .slice(-MAX_HISTORY_TURNS)
      .map((item: ChatTurnInput) => ({
        role: item.role,
        content: stripUnsafeControlChars(item.content).trim().slice(0, 1800),
      }));

    const systemInstruction =
      'You are the intelligent assistant inside Windows Dynamic Island. ' +
      'Format answers cleanly for a compact popover using concise headings (##), bullet lists (- item), ' +
      'numbered steps (1. item), inline code (`code`), and short code blocks when helpful. ' +
      'Keep replies accurate, direct, and concise without filler.';

    const promptInput = buildInputPrompt(rawQuery, rawContext, cleanHistory);
    const tools = webSearch ? [{type: 'google_search' as const}] : undefined;
    const generationConfig =
      requestedModel === 'gemini-4-hydrogen' ? {thinking_level: 'low' as const} : undefined;

    if (streamRequested) {
      res.setHeader('Content-Type', 'text/event-stream; charset=utf-8');
      res.setHeader('Cache-Control', 'no-cache, no-transform');
      res.setHeader('Connection', 'keep-alive');
      res.flushHeaders?.();
      res.write(': connected\n\n');

      const writeEvent = (payload: Record<string, unknown>) => {
        if (!res.writableEnded) {
          res.write(`data: ${JSON.stringify(payload)}\n\n`);
        }
      };

      const upstreamAbort = new AbortController();
      let aborted = false;
      res.on('close', () => {
        if (!res.writableEnded) {
          aborted = true;
          upstreamAbort.abort();
        }
      });

      try {
        const stream = await ai.interactions.create(
          {
            model: requestedModel,
            input: promptInput,
            system_instruction: systemInstruction,
            ...(tools ? {tools} : {}),
            ...(generationConfig ? {generation_config: generationConfig} : {}),
            stream: true,
            store: false,
          },
          {signal: upstreamAbort.signal, maxRetries: 0},
        );

        let assembled = '';
        let citations: SourceCitation[] = [];

        for await (const event of stream) {
          if (aborted) break;
          if (
            event.event_type === 'step.delta' &&
            event.delta?.type === 'text' &&
            event.delta.text
          ) {
            assembled += event.delta.text;
            writeEvent({type: 'delta', delta: event.delta.text, text: assembled});
          } else if (event.event_type === 'interaction.completed') {
            citations = extractCitationsFromSteps(event.interaction?.steps);
            if (!assembled.trim()) {
              const fallback = extractTextFromSteps(event.interaction?.steps).trim();
              if (fallback) {
                assembled = fallback;
                writeEvent({type: 'delta', delta: fallback, text: assembled});
              }
            }
          } else if (event.event_type === 'error') {
            const streamErrMsg =
              (event as {error?: {message?: string}}).error?.message ||
              'Gemini stream returned an error.';
            throw new Error(streamErrMsg);
          }
        }

        if (!aborted) {
          const finalAnswer = assembled.trim();
          if (!finalAnswer) {
            writeEvent({
              type: 'error',
              code: 'EMPTY_RESPONSE',
              error: 'AI returned an empty response. Try rephrasing your question.',
            });
          } else {
            writeEvent({
              type: 'done',
              answer: finalAnswer,
              model: requestedModel,
              webSearch,
              sources: citations,
            });
          }
        }
        res.end();
      } catch (err) {
        if (!aborted) {
          const formatted = formatGeminiError(err, webSearch);
          writeEvent({type: 'error', code: formatted.code, error: formatted.message});
        }
        res.end();
      } finally {
        releaseSlot();
      }
      return;
    }

    try {
      const interaction = await ai.interactions.create(
        {
          model: requestedModel,
          input: promptInput,
          system_instruction: systemInstruction,
          ...(tools ? {tools} : {}),
          ...(generationConfig ? {generation_config: generationConfig} : {}),
          store: false,
        },
        {maxRetries: 0},
      );

      const answer =
        interaction.output_text?.trim() || extractTextFromSteps(interaction.steps).trim();
      if (!answer) {
        res.status(502).json({
          code: 'EMPTY_RESPONSE',
          error: 'AI returned an empty response. Try rephrasing your question.',
        });
        return;
      }

      res.json({
        answer,
        model: requestedModel,
        provider: 'gemini',
        webSearch,
        sources: extractCitationsFromSteps(interaction.steps),
      });
    } catch (err) {
      const formatted = formatGeminiError(err, webSearch);
      res.status(formatted.status).json({
        code: formatted.code,
        error: formatted.message,
      });
    } finally {
      releaseSlot();
    }
  });

  app.get('/api/weather/search', async (req, res) => {
    const q = typeof req.query.q === 'string' ? req.query.q.trim() : '';
    if (q.length < 2 || q.length > 80) {
      res.json({results: []});
      return;
    }
    const cacheKey = `city:${q.toLowerCase()}`;
    const cached = getCached(weatherCache, cacheKey);
    if (cached) {
      res.json(cached);
      return;
    }

    try {
      const url = new URL('https://geocoding-api.open-meteo.com/v1/search');
      url.searchParams.set('name', q);
      url.searchParams.set('count', '6');
      url.searchParams.set('format', 'json');
      url.searchParams.set('language', 'en');

      const upstream = await fetch(url, {
        headers: {'User-Agent': 'WindowsDynamicIsland/1.0'},
        signal: AbortSignal.timeout(6000),
      });
      if (!upstream.ok) {
        res.status(502).json({error: 'City search failed', results: []});
        return;
      }
      const data = (await upstream.json()) as {
        results?: Array<{
          id?: number;
          name?: string;
          admin1?: string;
          country?: string;
          latitude?: number;
          longitude?: number;
        }>;
      };
      const results = (data.results ?? [])
        .filter(
          (r) =>
            typeof r.name === 'string' &&
            typeof r.latitude === 'number' &&
            typeof r.longitude === 'number',
        )
        .slice(0, 5)
        .map((r) => ({
          id: r.id ?? 0,
          name: r.name as string,
          region: [r.admin1, r.country]
            .filter((part): part is string => Boolean(part) && part !== r.name)
            .join(', '),
          latitude: r.latitude as number,
          longitude: r.longitude as number,
        }));
      const payload = {results};
      setCached(weatherCache, cacheKey, payload, 15 * 60_000);
      res.json(payload);
    } catch {
      res.status(502).json({error: 'City lookup unavailable', results: []});
    }
  });

  app.get('/api/weather/forecast', async (req, res) => {
    const latRaw = Number(req.query.lat);
    const lonRaw = Number(req.query.lon);
    if (
      !Number.isFinite(latRaw) ||
      !Number.isFinite(lonRaw) ||
      latRaw < -90 ||
      latRaw > 90 ||
      lonRaw < -180 ||
      lonRaw > 180
    ) {
      res.status(400).json({error: 'Valid latitude and longitude are required.'});
      return;
    }

    const lat = Math.round(latRaw * 100) / 100;
    const lon = Math.round(lonRaw * 100) / 100;
    const cacheKey = `forecast:${lat},${lon}`;
    const cached = getCached(weatherCache, cacheKey);
    if (cached) {
      res.json(cached);
      return;
    }

    try {
      const url = new URL('https://api.open-meteo.com/v1/forecast');
      url.searchParams.set('latitude', String(lat));
      url.searchParams.set('longitude', String(lon));
      url.searchParams.set('timezone', 'auto');
      url.searchParams.set(
        'current',
        'temperature_2m,apparent_temperature,weather_code,wind_speed_10m,is_day',
      );
      url.searchParams.set('hourly', 'temperature_2m,weather_code,is_day');
      url.searchParams.set('forecast_hours', '6');
      url.searchParams.set('wind_speed_unit', 'ms');

      const upstream = await fetch(url, {
        headers: {'User-Agent': 'WindowsDynamicIsland/1.0'},
        signal: AbortSignal.timeout(7000),
      });
      if (!upstream.ok) {
        res.status(502).json({error: 'Forecast unavailable'});
        return;
      }
      const data = await upstream.json();
      setCached(weatherCache, cacheKey, data, 10 * 60_000);
      res.json(data);
    } catch {
      res.status(502).json({error: 'Weather service unreachable'});
    }
  });

  app.get('/api/lyrics/search', async (req, res) => {
    const title = typeof req.query.title === 'string' ? req.query.title.trim() : '';
    const artist = typeof req.query.artist === 'string' ? req.query.artist.trim() : '';
    const duration = Number(req.query.duration || 0);
    if (!title || !artist || title.length > 140 || artist.length > 140) {
      res.json({syncedLyrics: ''});
      return;
    }

    const cacheKey = `lyrics:${artist.toLowerCase()}::${title.toLowerCase()}`;
    const cached = getCached<{syncedLyrics: string}>(lyricsCache, cacheKey);
    if (cached) {
      res.json(cached);
      return;
    }

    try {
      const url = new URL('https://lrclib.net/api/search');
      url.searchParams.set('track_name', title);
      url.searchParams.set('artist_name', artist);

      const upstream = await fetch(url, {
        headers: {'User-Agent': 'WindowsDynamicIsland/1.0'},
        signal: AbortSignal.timeout(4500),
      });
      if (!upstream.ok) {
        res.json({syncedLyrics: ''});
        return;
      }
      const rows = (await upstream.json()) as Array<{
        syncedLyrics?: string;
        duration?: number;
      }>;
      const best = rows
        .filter((r) => typeof r.syncedLyrics === 'string' && r.syncedLyrics.trim())
        .sort(
          (a, b) =>
            Math.abs((a.duration ?? 0) - duration) -
            Math.abs((b.duration ?? 0) - duration),
        )[0];

      const result = {syncedLyrics: best?.syncedLyrics ?? ''};
      setCached(lyricsCache, cacheKey, result, result.syncedLyrics ? 30 * 60_000 : 30_000);
      res.json(result);
    } catch {
      res.json({syncedLyrics: ''});
    }
  });

  app.use('/api', (_req, res) => {
    res.status(404).json({code: 'NOT_FOUND', error: 'API endpoint not found.'});
  });

  if (process.env.NODE_ENV !== 'production') {
    const {createServer: createViteServer} = await import('vite');
    const vite = await createViteServer({
      server: {middlewareMode: true},
      appType: 'spa',
    });
    app.use(vite.middlewares);
  } else {
    const distDir = path.resolve(__dirname, 'dist/web');
    const assetsDir = path.join(distDir, 'assets');
    if (fs.existsSync(assetsDir)) {
      app.use('/assets', express.static(assetsDir, {maxAge: '1y', immutable: true}));
    }
    app.use(express.static(distDir, {maxAge: 0}));
    app.get('*', (_req, res) => {
      const indexPath = path.join(distDir, 'index.html');
      if (fs.existsSync(indexPath)) {
        res.setHeader('Cache-Control', 'no-cache');
        res.sendFile(indexPath);
      } else {
        res.status(404).send('Build output not found.');
      }
    });
  }

  const server = app.listen(PORT, process.env.HOST || '127.0.0.1', () => {
    console.log(`Windows Dynamic Island server running at http://${process.env.HOST || '127.0.0.1'}:${PORT}`);
  });

  const shutdown = () => {
    server.close(() => process.exit(0));
  };
  process.once('SIGTERM', shutdown);
  process.once('SIGINT', shutdown);
}

createApp();
