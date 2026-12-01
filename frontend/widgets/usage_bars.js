// usage_bars: bars for cpu/memory/etc
// settings: source, fields (key name, or {key, label, max, unit})


Widgets.register('usage_bars', {
  create(body, settings) {
    const KNOWN = {
      cpu_pct: { label: 'CPU' },
      mem_pct: { label: 'Memory' },
    };
    const fields = (settings.fields || ['cpu_pct', 'mem_pct']).map((f) => {
      const field = typeof f === 'string' ? { key: f } : Object.assign({}, f);
      const pct = field.key.endsWith('_pct');
      return Object.assign(
        { label: field.key, max: pct ? 100 : 100, unit: pct ? '%' : '' },
        KNOWN[field.key] || {},
        field,
      );
    });

    const box = Widgets.el('div', 'bars');
    body.appendChild(box);
    const parts = fields.map((f, i) => {
      const row = Widgets.el('div', 'bar-row');
      const track = Widgets.el('div', 'bar-track');
      const fill = Widgets.el('div', 'bar-fill' + (f.key.endsWith('_pct') ? '' : ' alt'));
      const num = Widgets.el('span', 'bar-num', 'n/a');
      track.append(fill, num);
      row.append(Widgets.el('span', 'key', f.label), track);
      box.appendChild(row);
      return { fill, num };
    });

    return {
      update(frame) {
        const data = Widgets.get(frame, settings.source) || {};
        fields.forEach((f, i) => {
          const v = data[f.key];
          const unit = f.unit === '%' ? '%' : f.unit ? ' ' + f.unit : '';
          parts[i].num.textContent = v == null ? 'n/a' : Widgets.num(v, 1) + unit;
          parts[i].fill.style.width = v == null ? '0' : Math.min(100, (100 * v) / f.max) + '%';
        });
      },
    };
  },
});
