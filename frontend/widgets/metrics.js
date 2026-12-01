// metrics: table of numbers (block timings), smoothed and updated once a second
// settings: source, units (ms), fps


Widgets.register('metrics', {
  create(body, settings) {
    const SMOOTH = 0.04;      // weight of each new frame (lower = smoother)
    const REFRESH_MS = 1000;  // how often the text changes
    const table = Widgets.el('div', 'metrics');
    body.appendChild(table);

    const rows = {};
    const averages = {};
    let lastDraw = 0;

    function row(key, label, cls) {
      if (!rows[key]) {
        const r = Widgets.el('div', 'metric-row' + (cls ? ' ' + cls : ''));
        const k = Widgets.el('span', 'key', label);
        const v = Widgets.el('span', 'val', '--');
        r.append(k, v);
        table.appendChild(r);
        rows[key] = v;
      }
      return rows[key];
    }

    function smooth(key, v) {
      averages[key] = averages[key] == null ? v : averages[key] + SMOOTH * (v - averages[key]);
      return averages[key];
    }

    const ms = settings.units === 'ms';
    const show = (v) => (ms ? Widgets.num(v / 1000, 3) + ' ms' : Widgets.num(v, 2));

    return {
      update(frame) {
        const data = Widgets.get(frame, settings.source) || {};
        for (const [key, v] of Object.entries(data)) {
          if (typeof v === 'number') smooth(key, v);
        }
        const now = performance.now();
        if (now - lastDraw < REFRESH_MS && lastDraw !== 0) return;
        lastDraw = now;

        for (const key of Object.keys(data)) {
          if (key === 'total') continue;
          row(key, key === 'model' ? 'model (inference)' : key).textContent = show(averages[key]);
        }
        if (averages.total != null) {
          row('total', 'total', 'total').textContent = show(averages.total);
        }
        if (settings.fps) {
          row('_fps', 'App FPS').textContent = Widgets.num(Widgets.get(frame, settings.fps), 1);
        }
        if (ms && averages.total) {
          row('_max', 'Max FPS').textContent = Widgets.num(1e6 / averages.total, 1);
        }
      },
    };
  },
});
