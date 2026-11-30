/* Standalone replacement for the Artifact dashboard runtime.
 *
 * The page uses exactly four entry points:
 *   dash.draw(name, fn)  register a drawing and render it into [data-draw=name]
 *   dash.draw(name)      re-render an already-registered drawing
 *   dash.data(id)        {status, data} for an inlined dataset
 *   dash.colors          categorical palette, indexed by series
 *   dash.setLink(id)     reflect the open chapter in the URL
 *
 * SE_DATA is injected above this script by the build.
 */
(function () {
  'use strict';

  var registry = Object.create(null);
  var DATA = window.SE_DATA || {};

  function nodes(name) {
    return Array.prototype.slice.call(
      document.querySelectorAll('[data-draw="' + name + '"]')
    );
  }

  function render(name) {
    var fn = registry[name];
    if (!fn) return;
    nodes(name).forEach(function (el) {
      try {
        fn(el);
      } catch (err) {
        // A failed drawing must not take the rest of the page down.
        console.error('drawing "' + name + '" failed:', err);
        el.classList.remove('dash-skeleton');
      }
    });
  }

  window.dash = {
    // Categorical palette. Plain hex, so d3.color() can parse these — unlike
    // the var(--...) strings the artifact runtime handed out.
    colors: [
      '#4f7cc4', '#c4703f', '#3f9b77', '#9268b4',
      '#c2544c', '#7d8a33', '#3a8fa8', '#b0678a'
    ],

    data: function (id) {
      var rows = DATA[id];
      if (!rows) {
        console.error('dataset "' + id + '" is not bundled');
        return { status: 'error', data: null };
      }
      return { status: 'ok', data: rows };
    },

    draw: function (name, fn) {
      if (typeof fn === 'function') registry[name] = fn;
      render(name);
    },

    setLink: function (id) {
      try {
        history.replaceState(null, '', '#' + id);
      } catch (err) {
        /* file:// and some embeds disallow replaceState; the rail still works. */
      }
    }
  };

  /* The host re-ran a drawing whenever its container resized. That matters more
   * here than it first appears: chapters are toggled with [hidden], so a chart
   * inside a closed chapter measures zero width at first paint and would keep
   * that wrong width forever. A per-element ResizeObserver covers both cases —
   * window resize and a chapter being revealed — and nothing else needs to know.
   *
   * Only a *width* change triggers a redraw. Drawings change their container's
   * height, so observing height would loop. */
  var lastWidth = new WeakMap();
  var queued = new Set();
  var timer = null;

  function flush() {
    timer = null;
    var names = Array.from(queued);
    queued.clear();
    names.forEach(render);
  }

  if (typeof ResizeObserver === 'function') {
    var ro = new ResizeObserver(function (entries) {
      entries.forEach(function (entry) {
        var el = entry.target;
        var w = Math.round(el.clientWidth);
        if (w === 0) return;                 // still hidden; wait until shown
        if (lastWidth.get(el) === w) return; // height-only change, ignore
        lastWidth.set(el, w);
        var name = el.getAttribute('data-draw');
        if (name && registry[name]) queued.add(name);
      });
      if (queued.size && !timer) timer = setTimeout(flush, 120);
    });
    document.querySelectorAll('[data-draw]').forEach(function (el) {
      ro.observe(el);
    });
  } else {
    // Fallback for very old browsers: redraw everything on window resize.
    window.addEventListener('resize', function () {
      if (timer) clearTimeout(timer);
      timer = setTimeout(function () {
        timer = null;
        Object.keys(registry).forEach(render);
      }, 160);
    });
  }
}());
