// Fills the demo dropdown, opens /stream, builds the widgets when a "demo"
// message comes in and updates them on every "frame".


(function () {
  const grid = document.getElementById('grid');
  const select = document.getElementById('demo-select');
  const conn = document.getElementById('conn');
  const connText = document.getElementById('conn-text');
  const fpsLabel = document.getElementById('fps');
  const demoTitle = document.getElementById('demo-title');

  let widgets = [];  // [{name, instance}] for the current demo

  function loadDemoList() {
    return fetch('/demos')
      .then((r) => r.json())
      .then((demos) => {
        for (const d of demos) {
          const opt = document.createElement('option');
          opt.value = d.name;
          opt.textContent = d.title;
          select.appendChild(opt);
        }
      })
      .catch(() => showError('Could not read the demo list.'));
  }

  select.addEventListener('change', () => {
    Widgets.sendCommand({ cmd: 'load_demo', demo: select.value });
  });

  function buildDashboard(demo) {
    for (const w of widgets) {
      if (w.instance && w.instance.destroy) w.instance.destroy();
    }
    widgets = [];
    grid.innerHTML = '';

    demoTitle.textContent = demo.name.startsWith('_') ? '' : demo.title;
    demoTitle.title = demo.description || '';
    document.title = demo.name.startsWith('_') ? 'GP Edge AI' : demo.title + ' - GP Edge AI';
    select.value = demo.name.startsWith('_') ? '' : demo.name;
    fpsLabel.textContent = '-- fps';

    for (const settings of demo.dashboard) {
      const panel = document.createElement('section');
      panel.className = 'panel';
      panel.style.setProperty('--cols', settings.cols || 3);
      panel.style.setProperty('--rows', settings.rows || 1);
      if (settings.title) {
        const h = document.createElement('h2');
        h.className = 'panel-title';
        h.textContent = settings.title;
        panel.appendChild(h);
      }
      const body = document.createElement('div');
      body.className = 'panel-body';
      panel.appendChild(body);
      grid.appendChild(panel);

      const type = Widgets.types[settings.widget];
      if (!type) {
        showPanelError(body, 'Unknown widget "' + settings.widget + '"');
        continue;
      }
      try {
        widgets.push({ name: settings.widget, body, instance: type.create(body, settings, demo) });
      } catch (e) {
        console.error(e);
        showPanelError(body, settings.widget + ': ' + e.message);
      }
    }
  }

  function updateWidgets(frame) {
    if (frame.system && frame.system.fps != null) {
      fpsLabel.textContent = frame.system.fps.toFixed(1) + ' fps';
    }
    for (const w of widgets) {
      if (!w.instance || !w.instance.update) continue;
      try {
        w.instance.update(frame);
      } catch (e) {
        // keep going if one widget breaks
        if (!w.failed) console.error(w.name, e);
        w.failed = true;
      }
    }
  }

  function showPanelError(body, text) {
    const div = document.createElement('div');
    div.className = 'panel-error';
    div.textContent = text;
    body.appendChild(div);
  }

  const toast = document.getElementById('toast');
  let toastTimer = null;
  function showError(text) {
    toast.textContent = text;
    toast.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove('show'), 6000);
  }
  Widgets.showError = showError;

  function connect() {
    const source = new EventSource('/stream');
    source.onopen = () => {
      conn.classList.add('ok');
      connText.textContent = 'Connected';
    };
    source.onerror = () => {
      // EventSource reconnects on its own
      conn.classList.remove('ok');
      connText.textContent = 'Reconnecting...';
    };
    source.onmessage = (event) => {
      const msg = JSON.parse(event.data);
      if (msg.type === 'demo') buildDashboard(msg);
      else if (msg.type === 'frame') updateWidgets(msg);
      else if (msg.type === 'error') showError(msg.message);
    };
  }

  // dark theme for charts
  if (window.Chart) {
    Chart.defaults.color = Widgets.color('muted');
    Chart.defaults.borderColor = Widgets.color('line');
    Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
    Chart.defaults.font.size = 11;
  }

  loadDemoList().then(connect);
})();
