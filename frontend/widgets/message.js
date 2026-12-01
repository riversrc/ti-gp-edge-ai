// message: heading + text (welcome screen)
// settings: heading, text, arrow


Widgets.register('message', {
  create(body, settings) {
    const box = Widgets.el('div', 'message');
    if (settings.arrow === 'up') {
      const arrow = Widgets.el('div', 'arrow');
      arrow.innerHTML = '&uarr;';
      box.appendChild(arrow);
    }
    if (settings.heading) box.appendChild(Widgets.el('h1', '', settings.heading));
    if (settings.text) box.appendChild(Widgets.el('p', '', settings.text));
    body.appendChild(box);
    return {};
  },
});
