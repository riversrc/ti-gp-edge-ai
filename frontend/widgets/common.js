// Helpers shared by all widgets, plus the list of widget types.
// Each widget file calls Widgets.register(name, { create(body, settings, demo) })
// and create() returns { update(frame), destroy() }.


window.Widgets = {
  types: {},

  register(name, type) {
    this.types[name] = type;
  },

  // get(frame, 'outputs.score') -> frame.outputs.score
  get(obj, path) {
    if (!path) return undefined;
    let value = obj;
    for (const key of String(path).split('.')) {
      if (value == null) return undefined;
      value = value[key];
    }
    return value;
  },

  // color name from style.css, or any css color
  color(name) {
    if (!name) return undefined;
    const value = getComputedStyle(document.documentElement).getPropertyValue('--' + name).trim();
    return value || name;
  },

  seriesColors: ['blue', 'green', 'orange', 'purple', 'yellow', 'red'],

  // el('div', 'class', 'text')
  el(tag, className, text) {
    const e = document.createElement(tag);
    if (className) e.className = className;
    if (text != null) e.textContent = text;
    return e;
  },

  num(value, digits) {
    if (value == null || Number.isNaN(value)) return 'n/a';
    return Number(value).toLocaleString('en-US', {
      minimumFractionDigits: digits, maximumFractionDigits: digits,
    });
  },

  // POST /control
  sendCommand(command) {
    return fetch('/control', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(command),
    }).then((r) => {
      if (!r.ok) return r.json().then((j) => Widgets.showError(j.error || 'Command failed'));
    }).catch(() => Widgets.showError('Lost connection to the board.'));
  },

  showError(text) { console.error(text); },  // replaced by app.js
};
