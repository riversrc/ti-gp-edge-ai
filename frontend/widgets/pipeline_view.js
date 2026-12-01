// pipeline_view: shows the blocks in order with how long each takes
// settings: source (timing_us)


Widgets.register('pipeline_view', {
  create(body, settings, demo) {
    const box = Widgets.el('div', 'pipeline');
    body.appendChild(box);
    const times = {};
    const averages = {};
    let lastDraw = 0;

    const start = Widgets.el('span', 'pipe-arrow');
    start.innerHTML = 'window &rarr;';
    box.appendChild(start);
    (demo.pipeline || []).forEach((b, i) => {
      if (i > 0) {
        const arrow = Widgets.el('span', 'pipe-arrow');
        arrow.innerHTML = '&rarr;';
        box.appendChild(arrow);
      }
      const chip = Widgets.el('div', 'pipe-block ' + b.section);
      chip.append(Widgets.el('div', 'name', b.name), Widgets.el('div', 'sub', b.section));
      const t = Widgets.el('div', 'sub', '-- ms');
      chip.appendChild(t);
      times[b.name] = t;
      box.appendChild(chip);
    });

    return {
      update(frame) {
        const data = Widgets.get(frame, settings.source) || {};
        for (const [k, v] of Object.entries(data)) {
          averages[k] = averages[k] == null ? v : averages[k] + 0.04 * (v - averages[k]);
        }
        const now = performance.now();
        if (now - lastDraw < 1000 && lastDraw !== 0) return;
        lastDraw = now;
        for (const [name, el] of Object.entries(times)) {
          if (averages[name] != null) el.textContent = Widgets.num(averages[name] / 1000, 3) + ' ms';
        }
      },
    };
  },
});
