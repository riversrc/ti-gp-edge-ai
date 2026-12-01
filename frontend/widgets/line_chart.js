// line_chart: plots arrays that get replaced every frame (like the raw window)
// settings: source, series, x_label, y_label, y_min, y_max


Widgets.register('line_chart', {
  create(body, settings) {
    const box = Widgets.el('div', 'chart-box');
    const canvas = document.createElement('canvas');
    box.appendChild(canvas);
    body.appendChild(box);

    const names = settings.series || [];
    let length = 0;

    const chart = new Chart(canvas, {
      type: 'line',
      data: { labels: [], datasets: [] },
      options: {
        animation: false,
        responsive: true,
        maintainAspectRatio: false,
        normalized: true,
        elements: { point: { radius: 0 }, line: { borderWidth: 1.2, tension: 0 } },
        scales: {
          x: {
            ticks: { maxTicksLimit: 9 },
            grid: { display: false },
            title: { display: !!settings.x_label, text: settings.x_label },
          },
          y: {
            min: settings.y_min,
            max: settings.y_max,
            title: { display: !!settings.y_label, text: settings.y_label },
          },
        },
        plugins: {
          legend: { display: names.length > 1, position: 'top', labels: { boxWidth: 12 } },
          tooltip: { enabled: false },
        },
      },
    });

    function ensureDatasets(count) {
      while (chart.data.datasets.length < count) {
        const i = chart.data.datasets.length;
        const color = Widgets.color(Widgets.seriesColors[i % Widgets.seriesColors.length]);
        chart.data.datasets.push({ label: names[i] || 'series ' + (i + 1), data: [], borderColor: color, backgroundColor: color });
      }
    }

    return {
      update(frame) {
        let data = Widgets.get(frame, settings.source);
        if (!Array.isArray(data) || data.length === 0) return;
        if (!Array.isArray(data[0])) data = [data];  // a single series
        ensureDatasets(data.length);
        if (data[0].length !== length) {
          length = data[0].length;
          chart.data.labels = Array.from({ length }, (_, i) => i);
        }
        data.forEach((values, i) => { chart.data.datasets[i].data = values; });
        chart.update('none');
      },
      destroy() { chart.destroy(); },
    };
  },
});
