// history_bars: last N values as bars, with an optional threshold line
// settings: source, history, scale (log/linear), y_min, y_max, y_label, threshold


Widgets.register('history_bars', {
  create(body, settings) {
    const box = Widgets.el('div', 'chart-box');
    const canvas = document.createElement('canvas');
    box.appendChild(canvas);
    body.appendChild(box);

    const size = settings.history || 60;
    const threshold = settings.threshold;
    const below = Widgets.color('blue');
    const above = Widgets.color('red');
    const values = [];

    // chart.js plugin that draws the threshold line
    const thresholdLine = {
      id: 'thresholdLine',
      afterDatasetsDraw(chart) {
        if (threshold == null || !chart.chartArea) return;
        const { ctx, chartArea, scales } = chart;
        const y = scales.y.getPixelForValue(threshold);
        if (y < chartArea.top || y > chartArea.bottom) return;
        ctx.save();
        ctx.strokeStyle = Widgets.color('yellow');
        ctx.lineWidth = 1.5;
        ctx.setLineDash([5, 4]);
        ctx.beginPath();
        ctx.moveTo(chartArea.left, y);
        ctx.lineTo(chartArea.right, y);
        ctx.stroke();
        ctx.fillStyle = Widgets.color('yellow');
        ctx.textAlign = 'right';
        ctx.fillText('threshold ' + threshold, chartArea.right - 4, y - 4);
        ctx.restore();
      },
    };

    const chart = new Chart(canvas, {
      type: 'bar',
      data: {
        labels: Array.from({ length: size }, (_, i) => i),
        datasets: [{ data: [], backgroundColor: [], borderWidth: 0, categoryPercentage: 0.9, barPercentage: 0.9 }],
      },
      options: {
        animation: false,
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: { display: false },
          y: {
            type: settings.scale === 'log' ? 'logarithmic' : 'linear',
            min: settings.y_min,
            max: settings.y_max,
            title: { display: !!settings.y_label, text: settings.y_label },
            ticks: settings.scale === 'log'
              ? { callback: (v) => ([1, 2, 5].includes(v / 10 ** Math.floor(Math.log10(v))) ? v : null) }  // only label 1, 2, 5, 10, 20, 50...
              : {},
          },
        },
        plugins: { legend: { display: false }, tooltip: { enabled: false } },
      },
      plugins: [thresholdLine],
    });

    return {
      update(frame) {
        const v = Widgets.get(frame, settings.source);
        if (typeof v !== 'number') return;
        values.push(v);
        if (values.length > size) values.shift();
        // pad the front so new bars come in on the right
        const padded = new Array(size - values.length).fill(null).concat(values);
        chart.data.datasets[0].data = padded;
        chart.data.datasets[0].backgroundColor = padded.map((x) => (threshold != null && x > threshold ? above : below));
        chart.update('none');
      },
      destroy() { chart.destroy(); },
    };
  },
});
