// UserPromptSubmit hook: when the prompt is exactly "구현 승인" or "추가 설명",
// give Claude only the items checked on the board.
const fs = require('fs');
const path = require('path');

const MODES = { 구현승인: 'approve', 추가설명: 'explain' };

const ORDERS = {
  approve: [
    '[review-board] 사용자가 개선점 보드에서 아래 항목의 구현을 승인했다. 이 항목만 구현하고, 체크되지 않은 항목은 건드리지 마라.',
    '항목 하나를 끝낼 때마다 .review-board/items.json에서 그 항목의 status를 "done", approve를 false로 바꿔라. 끝나면 무엇을 바꿨는지 항목별로 짧게 보고하라.',
  ],
  explain: [
    '[review-board] 사용자가 개선점 보드에서 아래 항목의 추가 설명을 요청했다. 항목마다 무엇이 문제인지, 왜 중요한지, 어떻게 고칠지(관련 파일:라인 포함)를 설명하라. 코드는 수정하지 마라.',
    '설명을 마치면 .review-board/items.json에서 해당 항목의 explain을 false로 바꿔라.',
  ],
};

function build(prompt, projectDir) {
  const key = prompt.replace(/[\s.!。]/g, '');
  const mode = Object.hasOwn(MODES, key) && MODES[key];
  if (!mode) return '';
  const dir = path.join(projectDir, '.review-board');
  let items;
  try {
    items = JSON.parse(fs.readFileSync(path.join(dir, 'items.json'), 'utf8')).items || [];
  } catch {
    return '[review-board] 아직 분석 결과가 없다. 사용자에게 /review-board:analyze 를 먼저 실행하라고 안내하라.';
  }
  const picked = items.filter((i) => i[mode] && !(mode === 'approve' && i.status === 'done'));
  if (!picked.length) {
    let url = '';
    try { url = fs.readFileSync(path.join(dir, 'url'), 'utf8').trim(); } catch {}
    return `[review-board] 보드에 체크된 항목이 없다. 사용자에게 보드${url ? `(${url})` : ''}에서 먼저 체크하라고 안내하라.`;
  }
  const list = picked.map((i) => `- #${i.id} ${i.title}${i.detail ? ` — ${i.detail}` : ''}`);
  return [ORDERS[mode][0], ...list, ORDERS[mode][1]].join('\n');
}

module.exports = { build };

if (require.main === module) {
  let input = '';
  process.stdin.setEncoding('utf8');
  process.stdin.on('data', (c) => (input += c));
  process.stdin.on('end', () => {
    let hookInput = {};
    try { hookInput = JSON.parse(input); } catch {}
    const { prompt = '', cwd } = hookInput;
    const out = build(prompt, process.env.CLAUDE_PROJECT_DIR || cwd || process.cwd());
    if (out) process.stdout.write(out);
  });
}
