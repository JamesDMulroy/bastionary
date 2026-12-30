import { AsyncLocalStorage } from 'node:async_hooks';

export const requestIdStore = new AsyncLocalStorage<string>();

export type LogLevel = 'debug' | 'info' | 'warn' | 'error';

export type LogContext = Record<string, unknown>;

const isProd = process.env.NODE_ENV === 'production';

interface LoggingOutput {
  ts: string;
  level: LogLevel;
  id?: string;
  msg: string;
  ctx?: LogContext;
}

function log(level: LogLevel, msg: string, ctx?: LogContext): void {
  const ts = new Date().toISOString();
  let output: LoggingOutput;

  if (isProd) {
    output = {
      ts,
      level,
      msg,
      ctx,
    };
  } else {
    output = {
      ts,
      level,
      msg,
      ctx,
    };
  }

  if (ctx) {
    const filteredCtx: LogContext = {};
    for (const key of Object.keys(ctx)) {
      if (key !== 'reqId') {
        filteredCtx[key] = ctx[key];
      }
    }
    output.ctx = filteredCtx;
  }

  if (isProd) {
    const rid = requestIdStore.getStore();
    const jsonLine = JSON.stringify({ ts, level, msg, ...(rid ? { requestId: rid } : {}), ...(ctx ?? {}) });
    if (level === 'warn' || level === 'error') process.stderr.write(`${jsonLine}\n`);
    else process.stdout.write(`${jsonLine}\n`);
  } else {
    const rid = requestIdStore.getStore();
    if (rid) output.id = rid;
    const timeStr = ts.slice(11, 23);
    const ctxStr = output.ctx && Object.keys(output.ctx).length > 0 ? ` ${JSON.stringify(output.ctx)}` : '';
    const line = `${timeStr} [${output.level.toUpperCase()}] ${msg}${ctxStr}`;
    if (level === 'error') {
      console.error(line);
    } else if (level === 'warn') {
      console.warn(line);
    } else {
      console.log(line);
    }
  }
}

export const logger = {
  debug(msg: string, ctx?: LogContext) {
    log('debug', msg, ctx);
  },
  info(msg: string, ctx?: LogContext) {
    log('info', msg, ctx);
  },
  warn(msg: string, ctx?: LogContext) {
    log('warn', msg, ctx);
  },
  error(msg: string, ctx?: LogContext) {
    log('error', msg, ctx);
  },
  withRequestId(id: string, fn: () => unknown) {
    return requestIdStore.run(id, fn);
  },
};
