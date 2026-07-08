// evaluar_bpm.js — lógica del formulario de evaluación BPM

// Puntajes inyectados desde el template como variable global PUNTAJES_BPM
function selectResultado(reqId, valor, labelEl) {
    const radios = document.querySelectorAll(`input[data-req="${reqId}"]`);
    const colores = {
        'cumple':    { border: '#1A7A4A', bg: '#EAF5EE' },
        'no_cumple': { border: '#D63031', bg: '#FFF0F0' },
        'no_aplica': { border: '#6B7280', bg: '#F3F4F6' }
    };

    radios.forEach(r => {
        r.checked = (r.value === valor);
        const lbl = r.parentElement;
        const c   = colores[r.value];
        if (r.checked) {
            lbl.style.borderColor = c.border;
            lbl.style.background  = c.bg;
        } else {
            lbl.style.borderColor = '#D1D5DB';
            lbl.style.background  = 'transparent';
        }
    });

    // Borde de la fila
    const row = document.getElementById(`req-${reqId}`);
    if (row) {
        row.style.borderColor = colores[valor]?.border || '#D1D5DB';
    }

    actualizarContador();
}

function actualizarContador() {
    let cumple = 0, nc = 0, na = 0, pts = 0;
    document.querySelectorAll('input[name="resultado[]"]:checked').forEach(r => {
        const rid = parseInt(r.getAttribute('data-req'));
        if (r.value === 'cumple')    { cumple++; pts += (window.PUNTAJES_BPM[rid] || 0); }
        if (r.value === 'no_cumple') nc++;
        if (r.value === 'no_aplica') na++;
    });
    const elCumple = document.getElementById('cnt-cumple');
    const elNc     = document.getElementById('cnt-nc');
    const elNa     = document.getElementById('cnt-na');
    const elPts    = document.getElementById('cnt-pts');
    if (elCumple) elCumple.textContent = cumple;
    if (elNc)     elNc.textContent     = nc;
    if (elNa)     elNa.textContent     = na;
    if (elPts)    elPts.textContent    = pts;
}

document.addEventListener('DOMContentLoaded', () => {
    // Aplicar estilos iniciales a los valores ya guardados
    document.querySelectorAll('input[name="resultado[]"]').forEach(r => {
        if (r.checked) {
            const rid = parseInt(r.getAttribute('data-req'));
            selectResultado(rid, r.value, r.parentElement);
        }
    });
    actualizarContador();
});
