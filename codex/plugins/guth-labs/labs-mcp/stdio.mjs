import {lstatSync} from 'node:fs';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {isIP} from 'node:net';

const TOOL_NAMES = [
  'labs_experiment_create', 'labs_experiment_status', 'labs_experiment_pause',
  'labs_experiment_resume', 'labs_experiment_stop', 'labs_experiment_results',
];
const MAX_INPUT_LINE = 2 * 1024 * 1024;
const MAX_RESPONSE_BYTES = 32 * 1024 * 1024;
const REQUEST_TIMEOUT_MS = 15 * 60 * 1000;
const SAFE_ID = /^[A-Za-z0-9][A-Za-z0-9._-]{0,199}$/;
let sensitiveToken = '';
const DATASET_URI = /^guth-labs:\/\/experiment\/([A-Za-z0-9][A-Za-z0-9._-]{0,199})\/dataset\/([a-f0-9]{64})$/;
const RESPONSE_DATASET_HASH = /^[a-f0-9]{64}$/;

function configuration() {
  const rawBase = process.env.GUTH_LABS_URL;
  const tokenPath = process.env.GUTH_LABS_TOKEN_FILE;
  if (!rawBase || !tokenPath) throw new Error('Set GUTH_LABS_URL and GUTH_LABS_TOKEN_FILE explicitly.');
  let base;
  try { base = new URL(rawBase); } catch { throw new Error('GUTH_LABS_URL must be an explicit loopback HTTP or HTTPS URL.'); }
  const ip = isIP(base.hostname.replace(/^\[|\]$/g, ''));
  const host = base.hostname.toLowerCase().replace(/^\[|\]$/g, '');
  const loopback = host === 'localhost' || host === 'localhost.' || (ip === 4 && host.startsWith('127.')) || (ip === 6 && host === '::1');
  if (!['http:', 'https:'].includes(base.protocol) || !loopback || base.username || base.password || base.search || base.hash || (base.pathname !== '/' && base.pathname !== '')) {
    throw new Error('GUTH_LABS_URL must be a loopback HTTP or HTTPS origin without credentials, path, query, or fragment.');
  }
  if (tokenPath.trim() === '') throw new Error('GUTH_LABS_TOKEN_FILE must name an explicit private token file.');
  let stat;
  try { stat = lstatSync(tokenPath); } catch { throw new Error('GUTH_LABS_TOKEN_FILE could not be read.'); }
  if (!stat.isFile() || stat.isSymbolicLink()) throw new Error('GUTH_LABS_TOKEN_FILE must name a regular file, not a link.');
  if (process.platform !== 'win32' && (stat.mode & 0o077) !== 0) throw new Error('GUTH_LABS_TOKEN_FILE permissions must be private (0600 or stricter).');
  return {base: new URL(base.origin), tokenPath};
}

async function loadToken(path) {
  let token;
  try { token = (await readFile(path, 'utf8')).trim(); } catch { throw new Error('GUTH_LABS_TOKEN_FILE could not be read.'); }
  if (!token || /[\r\n]/.test(token) || token.length > 8192) throw new Error('GUTH_LABS_TOKEN_FILE must contain one nonempty bearer token line.');
  return token;
}

function safeApiMessage(payload, token) {
  const raw = payload?.error?.message ?? payload?.message ?? 'The Labs service rejected the request.';
  return String(raw).split(token).join('[redacted]').slice(0, 2000);
}

async function readBounded(response, limit) {
  const announced = Number(response.headers.get('content-length'));
  if (Number.isFinite(announced) && announced > limit) throw new Error('Labs response exceeded the configured size limit.');
  if (!response.body) return Buffer.alloc(0);
  const reader = response.body.getReader();
  const chunks = [];
  let length = 0;
  while (true) {
    const {done, value} = await reader.read();
    if (done) break;
    length += value.byteLength;
    if (length > limit) { await reader.cancel(); throw new Error('Labs response exceeded the configured size limit.'); }
    chunks.push(Buffer.from(value));
  }
  return Buffer.concat(chunks, length);
}

function apiError(status, payload, token) {
  const source = payload?.error && typeof payload.error === 'object' ? payload.error : payload;
  const clean = {};
  for (const key of ['code', 'field_errors', 'current_revision', 'retryable']) {
    if (source?.[key] !== undefined) clean[key] = source[key];
  }
  clean.status = status;
  clean.message = safeApiMessage(payload, token);
  const error = new Error(clean.message);
  error.api = clean;
  return error;
}

function makeClient({base, token}) {
  return async function request(method, path, {body, query = '', limit = MAX_RESPONSE_BYTES} = {}) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
    let response;
    try {
      const url = new URL(path + query, base);
      response = await fetch(url, {
        method, redirect: 'manual', signal: controller.signal,
        headers: {'authorization': `Bearer ${token}`, ...(body === undefined ? {} : {'content-type': 'application/json'})},
        ...(body === undefined ? {} : {body: JSON.stringify(body)}),
      });
    } catch {
      clearTimeout(timer);
      throw new Error('The local Labs service could not be reached; no retry was attempted.');
    }
    try {
      if (response.status >= 300 && response.status < 400) throw new Error('The Labs service returned a redirect; redirects are not followed.');
      const bytes = await readBounded(response, limit);
      let payload = null;
      if (bytes.length) {
        try { payload = JSON.parse(bytes.toString('utf8')); }
        catch { throw new Error('The Labs service returned a non-JSON response.'); }
      }
      if (!response.ok) throw apiError(response.status, payload, token);
      return payload;
    } finally { clearTimeout(timer); }
  };
}

function validateSchemaDocument(document) {
  if (document?.version !== 1) throw new Error('The native Labs instrument API version is unsupported.');
  if (!document || !Array.isArray(document.tools)) throw new Error('The native Labs schema endpoint returned an invalid tool list.');
  const byName = new Map();
  for (const item of document.tools) {
    if (!item || typeof item.name !== 'string' || typeof item.description !== 'string' || !item.inputSchema || typeof item.inputSchema !== 'object' || Array.isArray(item.inputSchema)) throw new Error('The native Labs schema endpoint returned an invalid tool descriptor.');
    if (byName.has(item.name)) throw new Error('The native Labs schema endpoint returned duplicate tool names.');
    byName.set(item.name, item);
  }
  if (TOOL_NAMES.some(name => !byName.has(name)) || byName.size !== TOOL_NAMES.length) throw new Error('The native Labs schema endpoint does not expose the expected six instrument tools.');
  return TOOL_NAMES.map(name => byName.get(name));
}

function validateId(id) {
  if (typeof id !== 'string' || !SAFE_ID.test(id) || id === '.' || id === '..') throw new Error('experiment_id must be a safe registered experiment identifier.');
  return encodeURIComponent(id);
}

function datasetLink(id, result) {
  const dataset = result?.dataset;
  const checksum = dataset?.checksum ?? dataset?.sha256;
  if (typeof checksum !== 'string' || !RESPONSE_DATASET_HASH.test(checksum)) return null;
  if (!Array.isArray(dataset.rows) || createHash('sha256').update(JSON.stringify(dataset.rows), 'utf8').digest('hex') !== checksum) throw new Error('The dataset rows did not match their native checksum.');
  return {type: 'resource_link', name: 'experiment dataset', uri: `guth-labs://experiment/${encodeURIComponent(id)}/dataset/${checksum}`, mimeType: typeof dataset.mediaType === 'string' ? dataset.mediaType : 'application/json'};
}

async function invoke(request, name, args) {
  if (!args || typeof args !== 'object' || Array.isArray(args)) throw new Error('Tool arguments must be a JSON object.');
  if (name === 'labs_experiment_create') return request('POST', '/labs/instruments/experiments', {body: args});
  const id = validateId(args.experiment_id);
  if (name === 'labs_experiment_status') return request('GET', `/labs/instruments/experiments/${id}`);
  if (name === 'labs_experiment_pause' || name === 'labs_experiment_resume' || name === 'labs_experiment_stop') {
    const action = name.slice('labs_experiment_'.length);
    return request('POST', `/labs/instruments/experiments/${id}/${action}`, {body: args});
  }
  if (name === 'labs_experiment_results') {
    const result = await request('GET', `/labs/instruments/experiments/${id}/results`);
    return {value: result, link: datasetLink(args.experiment_id, result)};
  }
  throw new Error('Unknown Labs instrument tool.');
}

function jsonLine(value) { const text = JSON.stringify(value); return sensitiveToken ? text.split(sensitiveToken).join('[redacted]') : text; }
function hasId(req) { return Object.prototype.hasOwnProperty.call(req, 'id'); }

async function main() {
  const config = configuration();
  const token = await loadToken(config.tokenPath);
  sensitiveToken = token;
  const request = makeClient({base: config.base, token});
  async function processLine(line) {
    let req;
    try {
      req = JSON.parse(line.toString('utf8'));
      if (!req || req.jsonrpc !== '2.0' || (typeof req.method !== 'string') || (hasId(req) && !['string', 'number'].includes(typeof req.id))) throw new Error('Invalid JSON-RPC request.');
      if (req.method.startsWith('notifications/')) return;
      if (!hasId(req)) return;
      let result;
      if (req.method === 'initialize') {
        result = {protocolVersion: typeof req.params?.protocolVersion === 'string' ? req.params.protocolVersion : '2025-06-18', capabilities: {tools: {}, resources: {listChanged: false}}, serverInfo: {name: 'guth-labs-mcp', version: '0.1.0'}};
      } else if (req.method === 'ping') result = {};
      else if (req.method === 'tools/list') {
        const schema = await request('GET', '/labs/instruments/schema');
        result = {tools: validateSchemaDocument(schema)};
      } else if (req.method === 'tools/call') {
        const {name, arguments: args = {}} = req.params || {};
        if (!TOOL_NAMES.includes(name)) throw new Error('Unknown Labs instrument tool.');
        const called = await invoke(request, name, args);
        const value = called?.value ?? called;
        const content = [{type: 'text', text: JSON.stringify(value)}];
        if (called?.link) content.push(called.link);
        result = {content, structuredContent: value, ...(called?.link ? {resourceLink: called.link.uri} : {})};
      } else if (req.method === 'resources/list') result = {resources: []};
      else if (req.method === 'resources/read') {
        const uri = req.params?.uri;
        const match = typeof uri === 'string' && DATASET_URI.exec(uri);
        if (!match) throw new Error('Unsupported Labs resource URI.');
        const [, rawId, expectedHash] = match;
        const id = validateId(rawId);
        const dataset = await request('GET', `/labs/instruments/experiments/${id}/dataset`, {limit: MAX_RESPONSE_BYTES});
        const actualHash = dataset?.checksum ?? dataset?.sha256;
        const computedHash = Array.isArray(dataset?.rows) ? createHash('sha256').update(JSON.stringify(dataset.rows), 'utf8').digest('hex') : null;
        if (actualHash !== expectedHash || computedHash !== expectedHash) throw new Error('The protected dataset checksum did not match its resource URI.');
        result = {contents: [{uri, mimeType: typeof dataset.mediaType === 'string' ? dataset.mediaType : 'application/json', text: JSON.stringify(dataset)}]};
      } else throw new Error('Unsupported MCP method.');
      process.stdout.write(jsonLine({jsonrpc: '2.0', id: req.id, result}) + '\n');
    } catch (error) {
      if (req && hasId(req)) {
        const isTool = req.method === 'tools/call' || req.method === 'resources/read';
        if (isTool) {
          const message = error?.api ? JSON.stringify(error.api) : String(error?.message || 'Labs request failed.');
          process.stdout.write(jsonLine({jsonrpc: '2.0', id: req.id, result: {isError: true, content: [{type: 'text', text: message}]}}) + '\n');
        } else {
          process.stdout.write(jsonLine({jsonrpc: '2.0', id: req.id, error: {code: -32000, message: String(error?.message || 'Labs request failed.').slice(0, 2000)}}) + '\n');
        }
      }
    }
  }
  let pending = Buffer.alloc(0);
  let droppingOversize = false;
  for await (const chunk of process.stdin) {
    let offset = 0;
    while (offset < chunk.length) {
      const newline = chunk.indexOf(0x0a, offset);
      const end = newline < 0 ? chunk.length : newline;
      const part = chunk.subarray(offset, end);
      offset = newline < 0 ? chunk.length : newline + 1;
      if (droppingOversize) {
        if (newline >= 0) {
          droppingOversize = false;
          process.stdout.write(jsonLine({jsonrpc: '2.0', id: null, error: {code: -32700, message: 'MCP input line exceeds the configured size limit.'}}) + '\n');
        }
        continue;
      }
      if (pending.length + part.length > MAX_INPUT_LINE) {
        pending = Buffer.alloc(0);
        if (newline >= 0) process.stdout.write(jsonLine({jsonrpc: '2.0', id: null, error: {code: -32700, message: 'MCP input line exceeds the configured size limit.'}}) + '\n');
        else droppingOversize = true;
        continue;
      }
      pending = Buffer.concat([pending, part]);
      if (newline >= 0) {
        if (pending.at(-1) === 0x0d) pending = pending.subarray(0, pending.length - 1);
        await processLine(pending);
        pending = Buffer.alloc(0);
      }
    }
  }
  if (!droppingOversize && pending.length) await processLine(pending);
}

main().catch(error => {
  process.stderr.write(`${String(error?.message || 'Labs MCP configuration failed.').slice(0, 2000)}\n`);
  process.exitCode = 1;
});
