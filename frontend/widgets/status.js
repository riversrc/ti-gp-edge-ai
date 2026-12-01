// status: big colored label with the score under it
// settings: source, value, value_label, digits, colors


Widgets.register('status', {
  create(body, settings) {
    const box = Widgets.el('div', 'status');
    const label = Widgets.el('div', 'label', '--');
    const value = Widgets.el('div', 'value', '');
    box.append(label, value);
    body.appendChild(box);

    const colors = settings.colors || {};
    const digits = settings.digits != null ? settings.digits : 2;
    const valueLabel = settings.value_label || 'Score';

    return {
      update(frame) {
        const text = Widgets.get(frame, settings.source);
        label.textContent = text == null ? '--' : text;
        label.style.color = Widgets.color(colors[text]) || '';
        if (settings.value) {
          value.textContent = valueLabel + ': ' + Widgets.num(Widgets.get(frame, settings.value), digits);
        }
      },
    };
  },
});
