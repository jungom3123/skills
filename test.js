// Self-check: node test.js
const assert = require('assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const http = require('http');
const { spawn, execFileSync } = require('child_process');
const { build } = require('./hooks/prompt');

const proj = fs.mkdtempSync(path.join(os.tmpdir(), 'rb-'));
const dir = path.join(proj, '.review-board');

// No board yet
assert.match(build('구현 승인', proj), /analyze/);
assert.strictEqual(build('그냥 질문', proj), '');

fs.mkdirSync(dir);
fs.writeFileSync(path.join(dir, 'items.json'), JSON.stringify({ items: [
  { id: 1, title: 'A', detail: 'a', approve: true, explain: false, status: 'open' },
  { id: 2, title: 'B', detail: 'b', approve: false, explain: true, status: 'open' },
  { id: 3, title: 'C', detail: 'c', approve: true, explain: false, status: 'done' },
] }));

const ok = build('구현승인.', proj);
assert.match(ok, /#1 A/);
assert.doesNotMatch(ok, /#2|#3/);
const ex = build(' 추가 설명 ', proj);
assert.match(ex, /#2 B/);
assert.doesNotMatch(ex, /#1|#3/);
assert.strictEqual(build('구현 승인해줘', proj), '');
assert.strictEqual(build('toString', proj), '');

// Real hook contract: JSON on stdin -> context on stdout
const hook = (stdin) => execFileSync(process.execPath, [path.join(__dirname, 'hooks/prompt.js')], {
  input: stdin, env: { ...process.env, CLAUDE_PROJECT_DIR: proj }, encoding: 'utf8',
});
assert.match(hook(JSON.stringify({ prompt: '구현 승인' })), /#1 A/);
assert.strictEqual(hook('not json'), '');

const req = (port, method, p, body, host = `127.0.0.1:${port}`) => new Promise((resolve, reject) => {
  const r = http.request({ port, method, path: p, headers: { Host: host, 'Content-Type': 'application/json' } }, (res) => {
    let d = '';
    res.on('data', (c) => (d += c));
    res.on('end', () => resolve({ status: res.statusCode, body: d }));
  });
  r.on('error', reject);
  r.end(body);
});

const srv = spawn(process.execPath, [path.join(__dirname, 'server.js'), proj], { env: { ...process.env, REVIEW_BOARD_NO_OPEN: '1' }, stdio: ['ignore', 'pipe', 'inherit'] });
let started = false;
srv.on('exit', (code) => {
  if (!started) { console.error(`server exited before start (code ${code})`); process.exitCode = 1; }
});
srv.stdout.once('data', async (d) => {
  started = true;
  const port = Number(new URL(d.toString().trim()).port);
  try {
    assert.strictEqual((await req(port, 'GET', '/')).status, 200);
    assert.strictEqual((await req(port, 'GET', '/api/items', null, 'evil.com')).status, 403);
    assert.strictEqual((await req(port, 'PATCH', '/api/items/2', '{"approve":true,"title":"x"}')).status, 200);
    assert.strictEqual((await req(port, 'PATCH', '/api/items/99', '{"approve":true}')).status, 404);
    assert.strictEqual((await req(port, 'PATCH', '/api/items/2', 'not json')).status, 400);
    const item = JSON.parse((await req(port, 'GET', '/api/items')).body).items[1];
    assert.strictEqual(item.approve, true);
    assert.strictEqual(item.title, 'B'); // only checkbox fields are writable
    assert.match(build('구현 승인', proj), /#2 B/);
    console.log('all checks passed');
  } catch (e) {
    console.error(e);
    process.exitCode = 1;
  } finally {
    srv.kill();
    fs.rmSync(proj, { recursive: true, force: true });
  }
});
