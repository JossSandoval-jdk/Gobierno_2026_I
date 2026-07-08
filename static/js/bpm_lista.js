// bpm_lista.js — gráfico de tendencia histórica BPM

document.addEventListener('DOMContentLoaded', () => {
    const canvas = document.getElementById('chartBpmHistorial');
    if (!canvas) return;

    fetch('/api/bpm/historial')
        .then(r => r.json())
        .then(d => {
            if (!d.labels.length) return;
            new Chart(canvas, {
                type: 'line',
                data: {
                    labels: d.labels,
                    datasets: [
                        {
                            label: '% Conformidad BPM',
                            data: d.data,
                            borderColor: '#1A7A4A',
                            backgroundColor: 'rgba(26,122,74,.08)',
                            borderWidth: 2.5,
                            pointBackgroundColor: '#1A7A4A',
                            pointRadius: 6,
                            fill: true,
                            tension: 0.3
                        },
                        {
                            label: 'Meta mínima (80%)',
                            data: d.labels.map(() => 80),
                            borderColor: '#F0A500',
                            borderWidth: 1.5,
                            borderDash: [6, 3],
                            pointRadius: 0,
                            fill: false
                        },
                        {
                            label: 'Excelente (95%)',
                            data: d.labels.map(() => 95),
                            borderColor: '#2D6BE4',
                            borderWidth: 1.5,
                            borderDash: [3, 3],
                            pointRadius: 0,
                            fill: false
                        }
                    ]
                },
                options: {
                    responsive: true,
                    plugins: {
                        legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 11 } } }
                    },
                    scales: {
                        y: { min: 0, max: 100, ticks: { callback: v => v + '%' } },
                        x: { grid: { display: false } }
                    }
                }
            });
        });
});
