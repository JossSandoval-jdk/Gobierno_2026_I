// resultado_bpm.js — gráfico de barras por sección en resultado BPM

document.addEventListener('DOMContentLoaded', () => {
    const canvas = document.getElementById('chartSecciones');
    if (!canvas) return;

    // Los datos llegan como variables globales inyectadas en el template
    new Chart(canvas, {
        type: 'bar',
        data: {
            labels: window.BPM_SEC_LABELS || [],
            datasets: [
                {
                    label: 'Pts obtenidos',
                    data: window.BPM_SEC_OK || [],
                    backgroundColor: '#1A7A4A',
                    borderRadius: 4
                },
                {
                    label: 'Pts perdidos',
                    data: window.BPM_SEC_NC || [],
                    backgroundColor: '#D63031',
                    borderRadius: 4
                }
            ]
        },
        options: {
            responsive: true,
            plugins: {
                legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 11 } } }
            },
            scales: {
                x: { stacked: true, grid: { display: false } },
                y: { stacked: true, ticks: { stepSize: 2 } }
            }
        }
    });
});
