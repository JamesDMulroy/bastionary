const DEFAULT_HOST = "0.0.0.0";
const DEFAULT_HTTP_PORT = 8080;

function isSet(value) {
  return value !== undefined && value !== "";
}

function parsePort(name, value) {
  if (!/^\d+$/.test(value)) throw new Error(`bad port ${name}`);
  const port = Number(value);
  if (port < 1 || port > 65535) throw new Error(`bad port ${name}`);
  return port;
}

function optionalListener(env, portName, hostName) {
  const host = isSet(env[hostName]) ? env[hostName] : DEFAULT_HOST;
  if (!isSet(env[portName])) return { host, port: null, enabled: false };
  return { host, port: parsePort(portName, env[portName]), enabled: true };
}

export function readListenConfig(env = process.env) {
  const httpPortName = isSet(env.PORT) ? "PORT" : "MAILSERVER_PORT";
  const http = {
    host: isSet(env.MAILSERVER_HTTP_HOST) ? env.MAILSERVER_HTTP_HOST : DEFAULT_HOST,
    port: isSet(env[httpPortName]) ? parsePort(httpPortName, env[httpPortName]) : DEFAULT_HTTP_PORT,
  };
  return {
    http,
    smtp: optionalListener(env, "MAILSERVER_SMTP_PORT", "MAILSERVER_SMTP_HOST"),
    sieve: optionalListener(env, "MAILSERVER_SIEVE_PORT", "MAILSERVER_SIEVE_HOST"),
  };
}
