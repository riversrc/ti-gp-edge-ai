// image: shows a picture
// settings: src


Widgets.register('image', {
  create(body, settings) {
    const box = Widgets.el('div', 'image');
    const img = document.createElement('img');
    img.src = settings.src;
    img.alt = settings.title || '';
    box.appendChild(img);
    body.appendChild(box);
    return {};
  },
});
