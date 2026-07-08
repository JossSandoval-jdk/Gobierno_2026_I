// base.js — código compartido en todas las páginas

// Mostrar fecha actual en el topbar
const d = new Date();
const fechaEl = document.getElementById('js-date');
if (fechaEl) {
    fechaEl.textContent = d.toLocaleDateString('es-PE', {
        weekday: 'long', day: 'numeric', month: 'long', year: 'numeric'
    });
}
