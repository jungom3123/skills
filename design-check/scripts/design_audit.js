// Design audit snippet: paste/evaluate in the page (browser devtools or a browser tool's JS eval).
// Returns JSON for 4 checks: 1 flow order, 2 pastel icon tiles, 3 duotone icons, 4 island UI.
// Run once per viewport (1440x900 and 375x812) — layouts and order differ.
(() => {
  const vw = innerWidth;
  const rect = el => el.getBoundingClientRect();
  const css = el => getComputedStyle(el);
  const visible = el => { const r = rect(el), s = css(el); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > 0; };
  const label = el => {
    const cls = (typeof el.className === 'string' ? el.className : el.getAttribute('class') || '').trim().split(/\s+/).slice(0, 3).join('.');
    const txt = (el.innerText || el.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 30);
    return `${el.tagName.toLowerCase()}${el.id ? '#' + el.id : ''}${cls ? '.' + cls : ''}${txt ? ` "${txt}"` : ''}`;
  };
  const parseColor = s => {
    const m = s && s.match(/rgba?\(([^)]+)\)/);
    if (!m) return null;
    const [r, g, b, a = 1] = m[1].split(/[\s,/]+/).filter(Boolean).map(Number);
    return { r, g, b, a };
  };
  const hsl = ({ r, g, b }) => {
    r /= 255; g /= 255; b /= 255;
    const max = Math.max(r, g, b), min = Math.min(r, g, b), l = (max + min) / 2, d = max - min;
    const s = d === 0 ? 0 : d / (1 - Math.abs(2 * l - 1));
    let h = 0;
    if (d) h = max === r ? ((g - b) / d) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
    return { h: Math.round((h * 60 + 360) % 360), s, l };
  };
  // pastel = light AND tinted; excludes white, near-white and neutral grays
  const isPastel = c => { if (!c || c.a < 0.3) return false; const { s, l } = hsl(c); return l >= 0.8 && l < 0.97 && s >= 0.25; };
  const hasBg = s => (parseColor(s.backgroundColor)?.a ?? 0) > 0.05 || s.backgroundImage.includes('gradient');

  // ---------- icons ----------
  const LIBS = [['lucide', /lucide/], ['phosphor', /\bph(-[a-z-]+)?\b|phosphor/], ['fontawesome', /\bfa[srlbdt]?\b|fa-/], ['heroicons', /heroicon/],
    ['material', /material-(icons|symbols)/], ['bootstrap', /\bbi-/], ['remix', /\bri-/], ['tabler', /tabler/], ['iconify', /iconify/]];
  const iconEls = [...document.querySelectorAll('svg, i, span[class*="icon" i], img[src$=".svg"], [class*="material-symbols"]')]
    .filter(el => visible(el) && !el.parentElement?.closest('svg'))
    .filter(el => { const r = rect(el); return r.width >= 10 && r.width <= 72 && r.height >= 10 && r.height <= 72; });
  const libOf = el => {
    let n = el;
    for (let i = 0; i < 3 && n; i++, n = n.parentElement) {
      const c = (n.getAttribute('class') || '') + ' ' + (n.getAttribute('data-icon') || '');
      for (const [name, re] of LIBS) if (re.test(c)) return name;
    }
    return el.tagName === 'IMG' ? 'svg-img' : el.tagName === 'svg' ? 'inline-svg' : 'unknown';
  };
  const toneOf = el => {
    const cls = (el.getAttribute('class') || '') + ' ' + (el.parentElement?.getAttribute('class') || '');
    if (/duotone|fa-duotone|\bfad\b/.test(cls)) return 'duotone';
    if (el.tagName !== 'svg') return 'unknown';
    const tones = new Set();
    for (const s of el.querySelectorAll('path, circle, rect, ellipse, polygon, polyline, line')) {
      const st = css(s), op = +st.opacity;
      for (const [paint, pop] of [[st.fill, +st.fillOpacity], [st.stroke, +st.strokeOpacity]]) {
        const c = parseColor(paint);
        if (c && c.a * pop * op > 0.02) tones.add(`${c.r},${c.g},${c.b}@${Math.round(c.a * pop * op * 10)}`);
      }
    }
    return tones.size === 0 ? 'unknown' : tones.size === 1 ? 'mono' : tones.size === 2 ? 'duotone' : 'multicolor';
  };
  const emoji = [...document.querySelectorAll('h1,h2,h3,h4,li,span,div,p')]
    .filter(el => el.children.length === 0 && visible(el) && /^\s*\p{Extended_Pictographic}/u.test(el.textContent))
    .slice(0, 10).map(label);

  // 2. pastel tiles: a small, roughly square ancestor (<= 2.6x icon) with pastel or gradient fill
  const tiles = [];
  for (const ic of iconEls) {
    const ir = rect(ic);
    let n = ic.parentElement;
    for (let i = 0; i < 3 && n; i++, n = n.parentElement) {
      const r = rect(n), s = css(n), ratio = r.width / r.height;
      if (r.width > ir.width * 2.6 || r.height > ir.height * 2.6) break;
      if (ratio < 0.7 || ratio > 1.45) continue;
      const bg = parseColor(s.backgroundColor);
      if (isPastel(bg) || s.backgroundImage.includes('gradient')) {
        tiles.push({ icon: label(ic), tile: label(n), bg: s.backgroundImage.includes('gradient') ? 'gradient' : s.backgroundColor, radius: s.borderRadius });
        break;
      }
    }
  }

  // ---------- 4. island UI ----------
  const bodyBg = parseColor(css(document.body).backgroundColor);
  const islands = { floatingBars: [], cards: [] };
  for (const el of document.querySelectorAll('body *')) {
    if (!visible(el) || el.closest('svg')) continue;
    const s = css(el), r = rect(el), radius = parseFloat(s.borderTopLeftRadius) || 0;
    if (radius < 12) continue;
    const shadow = s.boxShadow !== 'none', blur = /blur/.test(s.backdropFilter || s.webkitBackdropFilter || '');
    if ((s.position === 'fixed' || s.position === 'sticky') && r.width > vw * 0.4) {
      const detached = r.left >= 4 || vw - r.right >= 4 || (s.position === 'fixed' && parseFloat(s.top) >= 4) || (s.position === 'fixed' && parseFloat(s.bottom) >= 4);
      if (detached) islands.floatingBars.push({ el: label(el), radius: s.borderRadius, shadow, blur, inset: [Math.round(r.top), Math.round(r.left), Math.round(vw - r.right)] });
      continue;
    }
    if (r.width >= Math.min(vw * 0.28, 320) && r.height >= 120 && radius >= 16 && (shadow || (hasBg(s) && s.backgroundColor !== css(el.parentElement).backgroundColor))) {
      islands.cards.push({ node: el, el: label(el), w: Math.round(r.width), h: Math.round(r.height), radius: s.borderRadius, shadow, bg: s.backgroundColor });
    }
  }
  // keep outermost islands only (nested cards inside an island are reported via the parent)
  islands.cards = islands.cards.filter(c => !islands.cards.some(o => o !== c && o.node.contains(c.node))).map(({ node, ...c }) => c);

  // ---------- 1. flow order ----------
  const outline = [...document.querySelectorAll('h1, h2, h3')].filter(visible)
    .map(h => `${h.tagName} ${h.innerText.trim().replace(/\s+/g, ' ').slice(0, 50)}`);
  const reordered = [];
  for (const el of document.querySelectorAll('body *')) {
    if (!visible(el)) continue;
    const s = css(el);
    if (/reverse/.test(s.flexDirection) && s.display.includes('flex')) reordered.push({ el: label(el), why: `flex-direction: ${s.flexDirection}` });
    else if (s.order !== '0' && el.parentElement && /flex|grid/.test(css(el.parentElement).display)) reordered.push({ el: label(el), why: `order: ${s.order}` });
    else if (/dense/.test(s.gridAutoFlow)) reordered.push({ el: label(el), why: 'grid-auto-flow: dense' });
  }
  // step groups: siblings whose text starts with a step number; compare number order to visual (row-major) order
  const STEP = /^\s*(?:step\s*|단계\s*)?0?(\d{1,2})(?:\s*단계)?(?=[\s.):·\-]|$)/i;
  const stepGroups = [];
  for (const parent of document.querySelectorAll('ol, ul, div, section')) {
    const kids = [...parent.children].filter(visible);
    if (kids.length < 3 || kids.length > 10) continue;
    const nums = kids.map(k => { const m = (k.innerText || '').match(STEP); return m ? +m[1] : null; });
    const isOl = parent.tagName === 'OL';
    if (!isOl && nums.filter(n => n !== null).length < 3) continue;
    if (stepGroups.some(g => g.node.contains(parent))) continue; // already covered by an outer group
    const byPos = kids.map((k, i) => ({ i, r: rect(k) })).sort((a, b) => Math.abs(a.r.top - b.r.top) > 8 ? a.r.top - b.r.top : a.r.left - b.r.left);
    const visualNums = byPos.map(p => isOl && nums[p.i] === null ? p.i + 1 : nums[p.i]);
    const inOrder = visualNums.every((n, i) => i === 0 || n === null || visualNums[i - 1] === null || n > visualNums[i - 1]);
    const connectors = !!parent.querySelector('[class*="arrow" i], [class*="connector" i], [class*="line" i], [class*="timeline" i]');
    stepGroups.push({ node: parent, el: label(parent), count: kids.length, visualOrder: visualNums, inOrder, numbered: nums.every(n => n !== null) || isOl, connectors });
  }

  const iconSummary = {};
  for (const ic of iconEls) { const k = `${libOf(ic)}/${toneOf(ic)}`; iconSummary[k] = (iconSummary[k] || 0) + 1; }
  const libs = new Set(iconEls.map(libOf).filter(l => !['inline-svg', 'svg-img', 'unknown'].includes(l)));
  const tones = Object.keys(iconSummary).map(k => k.split('/')[1]);

  return {
    viewport: [innerWidth, innerHeight],
    '1_flow': { outline, stepGroups: stepGroups.map(({ node, ...g }) => g), reordered: reordered.slice(0, 15) },
    '2_pastelIconTiles': { count: tiles.length, items: tiles.slice(0, 15) },
    '3_duotoneIcons': {
      total: iconEls.length, byLibraryAndTone: iconSummary, mixedLibraries: libs.size > 1,
      nonDuotone: tones.filter(t => t === 'mono' || t === 'multicolor').length, emojiAsIcons: emoji,
    },
    '4_islandUI': { floatingBars: islands.floatingBars, cardCount: islands.cards.length, cards: islands.cards.slice(0, 15) },
  };
})()
