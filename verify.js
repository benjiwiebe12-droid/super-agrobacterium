/* Headless verification of dist/index.html.
 *
 * jsdom does no layout, so clientWidth is 0 and SVG text metrics are missing.
 * Those are stubbed below so layout-dependent drawings can run. What this
 * genuinely proves: the page's script executes without throwing, every
 * registered drawing renders into its container, and the data binding produces
 * real values rather than the "—" placeholder.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const file = path.join(__dirname, 'dist', 'index.html');
let html = fs.readFileSync(file, 'utf8');

// Serve d3 from node_modules instead of the CDN (no network in this check).
const d3Path = path.join(__dirname, 'node_modules', 'd3', 'dist', 'd3.min.js');
// A replacer *function*, not a string: minified d3 contains `$` sequences that
// a string replacement would interpret as capture-group references.
html = html.replace(/<script src="https:\/\/cdnjs[^"]*"[^>]*><\/script>/,
  () => '<script>' + fs.readFileSync(d3Path, 'utf8') + '</script>');

const errors = [];
const vc = new VirtualConsole();
vc.on('jsdomError', (e) => errors.push('jsdomError: ' + (e.message || e)));
vc.on('error', (...a) => errors.push('console.error: ' + a.join(' ')));

const dom = new JSDOM(html, {
  runScripts: 'dangerously',
  virtualConsole: vc,
  pretendToBeVisual: true,
  beforeParse(win) {
    // --- stubs for what jsdom does not implement ---
    Object.defineProperty(win.Element.prototype, 'clientWidth', {
      get() { return this.__w || 900; }, configurable: true,
    });
    Object.defineProperty(win.Element.prototype, 'offsetWidth', {
      get() { return 900; }, configurable: true,
    });
    Object.defineProperty(win.Element.prototype, 'offsetHeight', {
      get() { return 30; }, configurable: true,
    });
    const proto = win.SVGElement.prototype;
    proto.getComputedTextLength = function () {
      return (this.textContent || '').length * 6;
    };
    proto.getBBox = function () { return { x: 0, y: 0, width: 60, height: 12 }; };
    win.Element.prototype.getBoundingClientRect = function () {
      return { x: 0, y: 0, top: 0, left: 0, right: 100, bottom: 20, width: 100, height: 20 };
    };
    win.ResizeObserver = undefined; // exercise the documented fallback path
    win.scrollTo = () => {};        // jsdom does not implement it
  },
});

const { document } = dom.window;

// --- 1. script errors -------------------------------------------------------
console.log(errors.length ? '✗ ERRORS:' : '✓ no script errors');
errors.forEach((e) => console.log('   ' + e.slice(0, 220)));

// --- 2. every drawing rendered ---------------------------------------------
const targets = [...document.querySelectorAll('[data-draw]')];
const empty = [];
const skeleton = [];
targets.forEach((el) => {
  const name = el.getAttribute('data-draw');
  const txt = (el.textContent || '').trim();
  const kids = el.children.length;
  if (!txt && !kids) empty.push(name);
  if (el.classList.contains('dash-skeleton')) skeleton.push(name);
});
console.log(`\n✓ ${targets.length} data-draw targets`);
console.log(empty.length ? `✗ rendered nothing: ${empty.join(', ')}` : '✓ all rendered content');
console.log(skeleton.length ? `✗ still skeleton: ${skeleton.join(', ')}` : '✓ no leftover skeletons');

// --- 3. data binding produced real values ----------------------------------
console.log('\nKPI / figure values (these come from the datasets):');
const figs = ['lede_orig', 'kpi_orig', 'kpi_floor', 'kpi_runs', 'fix_before', 'fix_after', 'kpi_glmm'];
let dash = 0;
figs.forEach((n) => {
  const el = document.querySelector(`[data-draw="${n}"]`);
  const v = el ? (el.textContent || '').trim() : '(missing)';
  if (v === '—' || v === '' || v === '(missing)') dash++;
  console.log(`   ${n.padEnd(12)} ${v}`);
});
console.log(dash ? `✗ ${dash} figure(s) failed to bind` : '✓ all figures bound to data');

// --- 4. SVG actually drawn --------------------------------------------------
const svgs = document.querySelectorAll('svg');
const paths = document.querySelectorAll('svg path, svg line, svg rect, svg circle');
console.log(`\n✓ ${svgs.length} svg elements, ${paths.length} drawn marks`);

// --- 5. chapters ------------------------------------------------------------
const secs = [...document.querySelectorAll('section.se-chapter')];
const shown = secs.filter((s) => !s.hasAttribute('hidden'));
console.log(`✓ ${secs.length} chapters, ${shown.length} visible (${shown.map((s) => s.id).join(',') || 'none'})`);

const rail = document.querySelectorAll('.se-rail button[data-go]').length;
console.log(`✓ ${rail} rail buttons`);

/* --- 6. the [hidden] cascade ------------------------------------------------
 * jsdom's getComputedStyle does NOT apply the author cascade, so it cannot
 * check this: it reports display:none for a hidden chapter even when an author
 * rule overrides it. (Verified by removing the fix — jsdom still passed.)
 * So this is a structural check on the stylesheet instead.
 *
 * The risk: `.se-chapter { display: flex }` is an author rule and beats the
 * browser's user-agent [hidden] { display: none }, which once made every
 * chapter render at once. The guard is an author !important rule. */
const leaks = [];
const css = html.replace(/<!--[\s\S]*?-->/g, '');
if (!/\[hidden\]\s*\{[^}]*display:\s*none\s*!important/.test(css)) {
  leaks.push('missing [hidden] { display: none !important }');
}
// Any other !important display rule outside @media print could beat the guard.
// @media blocks nest, so find their extent by counting braces, not by regex.
function stripPrintBlocks(text) {
  let out = '';
  let i = 0;
  for (;;) {
    const m = /@media\s+print[^{]*\{/.exec(text.slice(i));
    if (!m) { out += text.slice(i); break; }
    const start = i + m.index;
    out += text.slice(i, start);
    let j = start + m[0].length;
    let depth = 1;
    while (j < text.length && depth > 0) {
      if (text[j] === '{') depth++;
      else if (text[j] === '}') depth--;
      j++;
    }
    i = j;
  }
  return out;
}
const screenCss = stripPrintBlocks(css);
const rivals = [...screenCss.matchAll(/([^{}]+)\{[^}]*display:[^;}]*!important/g)]
  .map((m) => m[1].trim().split('\n').pop().trim())
  .filter((sel) => !/^\[hidden\]$/.test(sel));
if (rivals.length) leaks.push('competing !important display rules: ' + rivals.join(' | '));
console.log(leaks.length ? '✗ ' + leaks.join('; ')
  : '✓ [hidden] guarded by !important, no competing display rules on screen');

const bad = errors.length || empty.length || skeleton.length || dash || leaks.length;
console.log(bad ? '\nRESULT: FAIL' : '\nRESULT: PASS');
process.exit(bad ? 1 : 0);
