// dashboard.js — gráficos Chart.js del Dashboard MEA01 AGROLAC

const VERDE  = '#1A7A4A';
const ROJO   = '#D63031';
const ACENTO = '#F0A500';
const AZUL   = '#2D6BE4';

// ── Banner meta ───────────────────────────────────────────────────────────────
const banner = document.getElementById('meta-banner');
const pctVal = document.getElementById('meta-pct-val');
if (banner) {
    const pct = parseFloat(banner.dataset.pct || 0);
    banner.style.background = pct >= 99
        ? 'linear-gradient(135deg,#0F5233,#1A7A4A)'
        : 'linear-gradient(135deg,#7A1A1A,#D63031)';
    if (pctVal) {
        pctVal.style.color = pct >= 99 ? '#7FFFC4' : '#FFD0D0';
    }
}

// ── Gráfico 1: Tendencia mensual ──────────────────────────────────────────────
fetch('/api/tendencia')
    .then(r => r.json())
    .then(d => {
        new Chart(document.getElementById('chartTendencia'), {
            type: 'line',
            data: {
                labels: d.labels,
                datasets: [
                    {
                        label: '% Conformidad',
                        data: d.data,
                        borderColor: VERDE,
                        backgroundColor: 'rgba(26,122,74,.08)',
                        borderWidth: 2.5,
                        pointBackgroundColor: VERDE,
                        pointRadius: 5,
                        fill: true,
                        tension: 0.3
                    },
                    {
                        label: 'Meta 99%',
                        data: d.labels.map(() => 99),
                        borderColor: ROJO,
                        borderWidth: 1.5,
                        borderDash: [6, 3],
                        pointRadius: 0,
                        fill: false
                    }
                ]
            },
            options: {
                responsive: true,
                plugins: { legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 11 } } } },
                scales: {
                    y: { min: 0, max: 100, ticks: { callback: v => v + '%' } },
                    x: { grid: { display: false } }
                }
            }
        });
    });

// ── Gráfico 2: Distribución de estados ───────────────────────────────────────
fetch('/api/distribucion')
    .then(r => r.json())
    .then(d => {
        const colores = d.labels.map(l => {
            if (l.includes('Conforme') || l.includes('Liberado')) return VERDE;
            if (l.includes('No'))   return ROJO;
            if (l.includes('Pendiente')) return ACENTO;
            return AZUL;
        });
        new Chart(document.getElementById('chartEstados'), {
            type: 'doughnut',
            data: {
                labels: d.labels,
                datasets: [{ data: d.data, backgroundColor: colores, borderWidth: 2, borderColor: '#fff' }]
            },
            options: {
                responsive: true,
                plugins: { legend: { position: 'bottom', labels: { boxWidth: 12, font: { size: 11 } } } }
            }
        });
    });

// ── Gráfico 3: Parámetros con más NC ─────────────────────────────────────────
fetch('/api/params_nc')
    .then(r => r.json())
    .then(d => {
        new Chart(document.getElementById('chartParams'), {
            type: 'bar',
            data: {
                labels: d.labels,
                datasets: [{
                    label: 'No conformidades',
                    data: d.data,
                    backgroundColor: ROJO,
                    borderRadius: 5,
                    borderSkipped: false
                }]
            },
            options: {
                indexAxis: 'y',
                responsive: true,
                plugins: { legend: { display: false } },
                scales: {
                    x: { ticks: { stepSize: 1 } },
                    y: { grid: { display: false } }
                }
            }
        });
    });
