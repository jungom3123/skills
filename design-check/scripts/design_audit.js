// Design audit snippet: paste/evaluate in the page (browser devtools or a browser tool's JS eval).
// Returns JSON for 12 checks: 1 flow order, 2 pastel icon tiles, 3 duotone icons, 4 island UI, 5 contrast, 6 touch targets,
// 7 typography, 8 color count, 9 radius/shadow, 10 focus, 11 CLS risk, 12 CTA duplication.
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
  const _cc = new Map(); let _ctx;
  const parseColor = s => {
    const m = s && s.match(/rgba?\(([^)]+)\)/);
    if (m) {
      const [r, g, b, a = 1] = m[1].split(/[\s,/]+/).filter(Boolean).map(Number);
      return { r, g, b, a };
    }
    // oklch/oklab/lab/color()/color-mix() come back un-normalized from getComputedStyle: let a 1x1 canvas convert (memoized)
    if (!s || !/^(oklch|oklab|lab|lch|color|color-mix|hsla?|hwb)\(/i.test(s.trim())) return null;
    if (_cc.has(s)) return _cc.get(s);
    let c = null;
    try {
      if (!_ctx) { const cv = document.createElement('canvas'); cv.width = cv.height = 1; _ctx = cv.getContext('2d', { willReadFrequently: true }); }
      _ctx.clearRect(0, 0, 1, 1); _ctx.fillStyle = '#0000'; _ctx.fillStyle = s; _ctx.fillRect(0, 0, 1, 1);
      const [r, g, b, a] = _ctx.getImageData(0, 0, 1, 1).data;
      c = { r, g, b, a: a / 255 };
    } catch (e) {}
    _cc.set(s, c);
    return c;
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

  // ---------- shared for 5-12 (no global cap; only expensive per-element work is sampled evenly across the page) ----------
  const vis = [...document.querySelectorAll('body *')].filter(el => !/^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE)$/.test(el.tagName) && !el.closest('svg') && visible(el));
  const sampled = {};
  const sample = (name, a, n) => { if (a.length <= n) return a; sampled[name] = `${n}/${a.length}`; return Array.from({ length: n }, (_, i) => a[Math.floor(i * a.length / n)]); };
  const tx = vis.filter(el => [...el.childNodes].some(n => n.nodeType === 3 && n.nodeValue.trim()));
  const txSet = new Set(tx);
  const tally = (m, k, n = 1) => m.set(k, (m.get(k) || 0) + n);
  const top = (m, n) => [...m].sort((a, b) => b[1] - a[1]).slice(0, n);
  const over = (f, b) => ({ r: f.r * f.a + b.r * (1 - f.a), g: f.g * f.a + b.g * (1 - f.a), b: f.b * f.a + b.b * (1 - f.a), a: 1 });
  const rgb = c => `rgb(${Math.round(c.r)},${Math.round(c.g)},${Math.round(c.b)})`;
  const px = v => parseFloat(v) || 0;

  // ---------- 5. contrast ----------
  const lum = ({ r, g, b }) => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const ratioOf = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  // effective bg: first opaque ancestor bg (semi-transparent layers composited); null when a bg-image is in the way
  const bgOf = el => {
    const layers = [];
    for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
      const s = css(n);
      if (s.backgroundImage !== 'none') return null;
      const c = parseColor(s.backgroundColor);
      if (c && c.a > 0) { layers.push(c); if (c.a >= 1) break; }
    }
    return layers.reduceRight((b, c) => over(c, b), { r: 255, g: 255, b: 255, a: 1 });
  };
  const c5 = { checked: 0, fails: 0, unknown: 0, items: [] };
  for (const el of sample('5_contrast', tx, 800)) {
    const s = css(el), bg = bgOf(el), fc = parseColor(s.color);
    if (!bg || !fc) { c5.unknown++; continue; }
    const fg = over(fc, bg), fs = px(s.fontSize), large = fs >= 24 || (fs >= 18.66 && +s.fontWeight >= 700);
    const ratio = ratioOf(fg, bg), need = large ? 3 : 4.5;
    c5.checked++;
    if (ratio < need) { c5.fails++; c5.items.push({ el: label(el), ratio: +ratio.toFixed(2), need, color: rgb(fg), bg: rgb(bg), size: `${Math.round(fs)}px/${s.fontWeight}` }); }
  }
  c5.items = c5.items.sort((a, b) => a.ratio - b.ratio).slice(0, 15);

  // ---------- 6. touch targets (mobile only) ----------
  let c6 = { skipped: 'desktop viewport' };
  if (vw < 768) {
    const hiddenSr = el => { const r = rect(el), s = css(el); return r.width < 2 || r.height < 2 || (s.clip !== 'auto' && s.clip !== '') || s.clipPath !== 'none'; }; // sr-only / skip links
    const ts = sample('6_touchTargets', vis.filter(el => el.matches('a, button, input:not([type=hidden]), select, textarea, [role=button], summary') && !hiddenSr(el)), 200)
      .filter(el => !(el.tagName === 'A' && css(el).display === 'inline' && el.parentElement?.textContent.replace(el.textContent, '').trim())); // inline text links exempt
    const small = ts.filter(el => { const r = rect(el); return Math.round(r.width) < 44 || Math.round(r.height) < 44; })
      .map(el => ({ el: label(el), w: Math.round(rect(el).width), h: Math.round(rect(el).height) }));
    const tooClose = [];
    for (let i = 0; i < ts.length; i++) for (let j = i + 1; j < ts.length; j++) {
      const a = ts[i], b = ts[j];
      if (a.contains(b) || b.contains(a)) continue;
      const ra = rect(a), rb = rect(b), dx = Math.max(ra.left - rb.right, rb.left - ra.right, 0), dy = Math.max(ra.top - rb.bottom, rb.top - ra.bottom, 0);
      if (!dx && !dy) continue; // overlapping
      const gap = dx && dy ? Math.hypot(dx, dy) : Math.max(dx, dy);
      if (gap < 8) tooClose.push({ a: label(a), b: label(b), gap: +gap.toFixed(1) });
    }
    c6 = { total: ts.length, small: small.slice(0, 15), smallCount: small.length, tooClose: tooClose.slice(0, 15), tooCloseCount: tooClose.length };
  }

  // ---------- 7. typography ----------
  const sizeMap = new Map();
  tx.forEach(el => tally(sizeMap, Math.round(px(css(el).fontSize))));
  const lineH = s => { const v = parseFloat(s.lineHeight); return isNaN(v) ? 1.2 * px(s.fontSize) : v; };
  const longHeadings = vis.filter(el => /^H[1-3]$/.test(el.tagName)).map(el => {
    const s = css(el), lines = Math.round((rect(el).height - px(s.paddingTop) - px(s.paddingBottom)) / lineH(s));
    return { el: label(el), lines };
  }).filter(h => h.lines > 2).slice(0, 10);
  const smallBody = tx.filter(el => /^(P|LI)$/.test(el.tagName) && px(css(el).fontSize) < 16);
  const longLines = [];
  for (const el of tx.filter(el => el.tagName === 'P')) {
    const t = el.textContent.replace(/\s+/g, ''), s = css(el), fs = px(s.fontSize);
    if (t.length < 60) continue;
    const hangul = (t.match(/[가-힣]/g) || []).length / t.length > 0.5, w = rect(el).width - px(s.paddingLeft) - px(s.paddingRight);
    const cpl = Math.min(Math.round(w / (hangul ? fs : 0.5 * fs)), t.length), limit = hangul ? 45 : 75;
    if (cpl > limit) longLines.push({ el: label(el), charsPerLine: cpl, limit, script: hangul ? 'hangul' : 'latin' });
  }
  const c7 = {
    sizes: [...sizeMap].sort((a, b) => a[0] - b[0]).map(([size, count]) => ({ px: size, count })), steps: sizeMap.size, tooManySteps: sizeMap.size > 4,
    longHeadings, smallBody: { count: smallBody.length, samples: smallBody.slice(0, 10).map(el => `${label(el)} ${Math.round(px(css(el).fontSize))}px`) }, longLines: longLines.slice(0, 10),
  };

  // ---------- 8. color count ----------
  const colors = new Map();
  const addColor = s => { const c = parseColor(s); if (c && c.a > 0.05) tally(colors, rgb(c)); };
  for (const el of vis) {
    const s = css(el);
    if (txSet.has(el)) addColor(s.color);
    addColor(s.backgroundColor);
    for (const d of ['Top', 'Right', 'Bottom', 'Left']) if (px(s['border' + d + 'Width']) > 0 && s['border' + d + 'Style'] !== 'none') addColor(s['border' + d + 'Color']);
  }
  for (const el of sample('8_svg', [...document.querySelectorAll('svg path, svg circle, svg rect, svg ellipse, svg polygon, svg polyline, svg line')].filter(el => !el.closest('symbol, defs') && visible(el.closest('svg'))), 200)) { const s = css(el); addColor(s.fill); addColor(s.stroke); }
  // cluster accents around the most-used hues; distance is to the seed hue only, so blue→purple can't chain into one group
  const accents = [...colors].map(([k, n]) => ({ k, n, h: hsl(parseColor(k)) })).filter(a => a.h.s >= 0.35 && a.h.l >= 0.2 && a.h.l <= 0.85).sort((a, b) => b.n - a.n);
  const hueDist = (a, b) => Math.min(Math.abs(a - b), 360 - Math.abs(a - b));
  const groups = [];
  for (const a of accents) {
    const g = groups.find(g => hueDist(g.hue, a.h.h) <= 20);
    if (g) g.count += a.n; else groups.push({ hue: a.h.h, count: a.n, sample: a.k });
  }
  const accentHues = groups.sort((a, b) => b.count - a.count);
  const c8 = { accentHues, accentCount: accentHues.length, tooManyAccents: accentHues.length > 2, palette: top(colors, 12).map(([color, count]) => ({ color, count })) };

  // ---------- 9. radius / shadow ----------
  const radii = new Map(), shadows = new Map();
  for (const el of vis) {
    const s = css(el), r = rect(el), toks = s.borderRadius.split(/[\s/]+/).filter(Boolean);
    if (toks.some(t => px(t) > 0)) {
      const pill = toks.some(t => t.endsWith('%') ? px(t) >= 50 : px(t) >= 9999 || px(t) >= Math.min(r.width, r.height) / 2);
      tally(radii, pill ? 'pill' : new Set(toks).size > 1 ? toks.join(' ') : toks[0]);
    }
    if (s.boxShadow !== 'none') tally(shadows, s.boxShadow);
  }
  const radiusSteps = [...radii.keys()].filter(k => k !== 'pill').length;
  const c9 = {
    radii: top(radii, 15).map(([value, count]) => ({ value, count })), radiusSteps, tooManyRadii: radiusSteps > 3,
    shadows: top(shadows, 15).map(([value, count]) => ({ value, count })), shadowSteps: shadows.size, tooManyShadows: shadows.size > 2,
  };

  // ---------- 10. focus ----------
  const alpha = c => parseColor(c)?.a ?? 0;
  const suppressed = new Set();
  const scanRules = rules => {
    for (const r of rules) {
      try { if (r.styleSheet) scanRules(r.styleSheet.cssRules); if (r.cssRules) scanRules(r.cssRules); } catch (e) { /* @import cross-origin; nested/grouping rules */ }
      if (!r.selectorText || !/:focus(?![-\w])/.test(r.selectorText) || /:not\(:focus-visible\)/.test(r.selectorText)) continue;
      const st = r.style, transparent = /^transparent$/i.test(st.outlineColor) || (!!parseColor(st.outlineColor) && alpha(st.outlineColor) === 0);
      const off = st.outlineStyle === 'none' || /^(none|0)(px)?$/.test(st.outline) || /^0(px)?$/.test(st.outlineWidth) || transparent;
      const repl = (st.boxShadow && st.boxShadow !== 'none') || st.borderColor || st.border || st.borderBottom;
      if (off && !repl) suppressed.add(r.selectorText);
    }
  };
  for (const sh of document.styleSheets) { try { scanRules(sh.cssRules); } catch (e) { /* cross-origin */ } }
  // only count visible indicators: outline needs width, style and non-transparent color; shadows need a non-transparent color
  const snap = el => {
    const s = css(el), bs = s.boxShadow;
    const outline = s.outlineStyle !== 'none' && px(s.outlineWidth) > 0 && alpha(s.outlineColor) > 0 ? [s.outlineStyle, s.outlineWidth, s.outlineColor].join(' ') : 'none';
    const shadow = bs === 'none' || !(bs.match(/(?:rgba?|oklch|oklab|lab|lch|color)\([^)]*\)/g) || []).some(c => alpha(c) > 0) ? 'none' : bs;
    return [outline, shadow, s.borderTopColor, s.borderBottomColor, s.backgroundColor, s.textDecorationLine].join('|');
  };
  const prevFocus = document.activeElement, sx = scrollX, sy = scrollY, noInd = [];
  let tested = 0;
  const focusables = vis.filter(el => el.matches('a[href], button, input:not([type=hidden]), select, textarea, summary, [tabindex]:not([tabindex="-1"])') && !el.disabled);
  const isForm = el => /^(INPUT|SELECT|TEXTAREA)$/.test(el.tagName); // form controls: CSSOM scan only (focus() can trigger side effects)
  for (const el of sample('10_focus', focusables.filter(el => !isForm(el)), 30)) {
    const sa = el.getAttribute('style');
    el.style.transition = 'none'; // computed style must not be mid-transition
    const a = snap(el);
    try { el.focus({ preventScroll: true }); } catch (e) {}
    if (document.activeElement === el) { tested++; if (snap(el) === a) noInd.push(label(el)); }
    el.blur();
    if (sa === null) el.removeAttribute('style'); else el.setAttribute('style', sa);
  }
  if (prevFocus && prevFocus !== document.body) prevFocus.focus({ preventScroll: true });
  scrollTo(sx, sy);
  const c10 = { tested, formControlsSkipped: focusables.filter(isForm).length, docFocused: document.hasFocus(), noIndicator: noInd.slice(0, 15), suppressedRules: [...suppressed].slice(0, 15) };

  // ---------- 11. CLS risk ----------
  // query directly: unloaded lazy images are 0x0 and fail visible(); drop only display:none (no client rects) / visibility:hidden
  const media = [...document.querySelectorAll('img, video, iframe')].filter(el => el.getClientRects().length > 0 && css(el).visibility !== 'hidden');
  const unsized = media.filter(el => !(el.hasAttribute('width') && el.hasAttribute('height')) && css(el).aspectRatio === 'auto');
  const c11 = { total: media.length, unsizedCount: unsized.length, unsized: unsized.slice(0, 15).map(el => ({ el: label(el), w: Math.round(rect(el).width), h: Math.round(rect(el).height) })) };

  // ---------- 12. CTA duplication ----------
  const CTA_RE = /문의|상담|신청|시작|무료|체험|구매|예약|가입|다운로드|견적|\b(?:contact|get started|start|sign ?up|try|book|demo|buy|quote)\b/i;
  const bands = new Map();
  let ctaN = 0;
  for (const el of sample('12_cta', vis.filter(el => el.matches('a, button, [role=button]')), 1000)) {
    const s = css(el), text = (el.innerText || el.value || '').trim().replace(/\s+/g, ' ');
    const bd = ['Top', 'Right', 'Bottom', 'Left'].some(d => px(s['border' + d + 'Width']) > 0 && s['border' + d + 'Style'] !== 'none' && (parseColor(s['border' + d + 'Color'])?.a ?? 0) > 0);
    const btnLike = ((parseColor(s.backgroundColor)?.a ?? 0) > 0.05 || bd) && Math.max(px(s.paddingTop), px(s.paddingLeft)) >= 8;
    if (!CTA_RE.test(text) && !btnLike) continue;
    ctaN++;
    const key = `${s.backgroundColor} | ${s.color} | ${Math.round(px(s.fontSize))}px | ${s.fontWeight}`, k = Math.floor((rect(el).top + scrollY) / innerHeight) + '#' + key;
    if (!bands.has(k)) bands.set(k, []);
    bands.get(k).push(text.slice(0, 30) || label(el));
  }
  const c12 = { candidates: ctaN, bands: [...bands].filter(([, t]) => t.length >= 3).slice(0, 10).map(([k, texts]) => ({ band: +k.split('#')[0], style: k.slice(k.indexOf('#') + 1), texts: texts.slice(0, 8) })) };

  return {
    viewport: [innerWidth, innerHeight],
    sampling: { totalVisible: vis.length, sampled, truncated: Object.keys(sampled).length > 0 },
    '1_flow': { outline, stepGroups: stepGroups.map(({ node, ...g }) => g), reordered: reordered.slice(0, 15) },
    '2_pastelIconTiles': { count: tiles.length, items: tiles.slice(0, 15) },
    '3_duotoneIcons': {
      total: iconEls.length, byLibraryAndTone: iconSummary, mixedLibraries: libs.size > 1,
      nonDuotone: tones.filter(t => t === 'mono' || t === 'multicolor').length, emojiAsIcons: emoji,
    },
    '4_islandUI': { floatingBars: islands.floatingBars, cardCount: islands.cards.length, cards: islands.cards.slice(0, 15) },
    '5_contrast': c5, '6_touchTargets': c6, '7_typography': c7, '8_colorCount': c8, '9_radiusShadow': c9,
    '10_focus': c10, '11_cls': c11, '12_ctaDuplication': c12,
  };
})()
