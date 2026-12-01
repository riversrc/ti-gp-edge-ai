// scenario_buttons: one button per scenario, click to switch
// settings: source, icons (folder with <id>.svg files)


Widgets.register('scenario_buttons', {
  create(body, settings, demo) {
    const scenarios = Widgets.get(demo, settings.source || 'scenarios') || [];
    const list = Widgets.el('div', 'scenario-list');
    const buttons = {};

    for (const s of scenarios) {
      const btn = Widgets.el('button', 'scenario-btn');
      btn.type = 'button';
      if (settings.icons) {
        const img = document.createElement('img');
        img.src = settings.icons + s.id + '.svg';
        img.alt = '';
        img.onerror = () => img.remove();
        btn.appendChild(img);
      }
      btn.appendChild(Widgets.el('span', '', s.label));
      btn.addEventListener('click', () => {
        setActive(s.id);  // show it right away; the next frame confirms it
        Widgets.sendCommand({ cmd: 'set_scenario', scenario: s.id });
      });
      buttons[s.id] = btn;
      list.appendChild(btn);
    }
    body.appendChild(list);

    let active = null;
    function setActive(id) {
      if (id === active) return;
      active = id;
      for (const [key, btn] of Object.entries(buttons)) btn.classList.toggle('active', key === id);
    }
    setActive(demo.active_scenario);

    return {
      update(frame) { setActive(frame.scenario); },
    };
  },
});
