// Serves the review board for <project>/.review-board/items.json. Usage: node server.js [projectDir]
const http = require('http');
const fs = require('fs');
const path = require('path');
const { exec } = require('child_process');

const dir = path.join(path.resolve(process.argv[2] || process.cwd()), '.review-board');
const file = path.join(dir, 'items.json');
const page = fs.readFileSync(path.join(__dirname, 'index.html'));

const load = () => JSON.parse(fs.readFileSync(file, 'utf8'));
const save = (data) => {
  fs.writeFileSync(file + '.tmp', JSON.stringify(data, null, 2));
  fs.renameSync(file + '.tmp', file);
};

const server = http.createServer((req, res) => {
  const send = (code, body, type = 'application/json; charset=utf-8') => {
    res.writeHead(code, { 'Content-Type': type });
    res.end(body);
  };
  // Block DNS-rebinding: only answer requests addressed to this loopback port.
  const port = server.address().port;
  if (![`127.0.0.1:${port}`, `localhost:${port}`].includes(req.headers.host)) return send(403, '{}');
  if (req.method === 'GET' && req.url === '/') return send(200, page, 'text/html; charset=utf-8');
  if (req.method === 'GET' && req.url === '/api/items') {
    try { return send(200, JSON.stringify(load())); } catch { return send(500, '{"items":[]}'); }
  }
  const m = req.method === 'PATCH' && req.url.match(/^\/api\/items\/(\d+)$/);
  if (!m) return send(404, '{}');
  let body = '';
  req.setEncoding('utf8');
  req.on('data', (c) => (body += c));
  req.on('end', () => {
    try {
      const patch = JSON.parse(body);
      const data = load();
      const item = data.items.find((i) => i.id === Number(m[1]));
      if (!item) return send(404, '{}');
      for (const k of ['approve', 'explain']) if (typeof patch[k] === 'boolean') item[k] = patch[k];
      save(data);
      send(200, JSON.stringify(item));
    } catch {
      send(400, '{}');
    }
  });
});

server.listen(Number(process.env.REVIEW_BOARD_PORT) || 0, '127.0.0.1', () => {
  const url = `http://127.0.0.1:${server.address().port}/`;
  fs.writeFileSync(path.join(dir, 'url'), url);
  console.log(url);
  if (process.env.REVIEW_BOARD_NO_OPEN) return;
  const opener = { win32: 'start ""', darwin: 'open' }[process.platform] || 'xdg-open';
  exec(`${opener} "${url}"`);
});
