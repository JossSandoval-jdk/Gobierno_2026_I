-- ════════════════════════════════════════════════════════════════════════════
--  AGROLAC · Sistema MEA01 — Datos de ejemplo
-- ════════════════════════════════════════════════════════════════════════════

USE agrolac;

-- ── USUARIOS ─────────────────────────────────────────────────────────────────
-- Contraseñas de prueba (cámbialas en producción):
--   admin      / admin123      -> rol administrador
--   inspector1 / inspector123  -> rol inspector
INSERT INTO usuarios (nombre_completo, usuario, password_hash, rol) VALUES
('Administrador del Sistema', 'admin',
 'pbkdf2:sha256:1000000$3C30layx2MYTkrTZ$296f19c99102c019aed43c25e75d55bfafa1d0a14c3a4460864acd4bcaa4b450',
 'administrador'),
('María Fernanda Ríos', 'inspector1',
 'pbkdf2:sha256:1000000$VWoMSuYyIHniNrwF$965da4f649c888e352bece2bb0b6f46bd461e313a3d7f1dcf72ada7805b797c7',
 'inspector');

-- ── PRODUCTOS ────────────────────────────────────────────────────────────────
INSERT INTO productos (nombre, categoria) VALUES
('Leche Fresca Pasteurizada',   'lacteos_frescos'),
('Yogurt Natural',              'lacteos_frescos'),
('Queso Fresco',                'lacteos_madurados'),
('Queso Andino',                'lacteos_madurados'),
('Mantequilla',                 'derivados'),
('Manjar Blanco',               'derivados');

-- ── PARÁMETROS DE CALIDAD ─────────────────────────────────────────────────────
INSERT INTO parametros_calidad (nombre, unidad, valor_min, valor_max, critico, categoria) VALUES
('pH',                     'pH',    6.500, 6.800, 1, 'fisicoquimico'),
('Acidez titulable',       '%',     0.140, 0.180, 1, 'fisicoquimico'),
('Densidad',               'g/mL',  1.028, 1.034, 0, 'fisicoquimico'),
('Grasa',                  '%',     3.000, 4.500, 0, 'fisicoquimico'),
('Temperatura de recepción','°C',    0.000, 4.000, 1, 'fisicoquimico'),
('Coliformes totales',     'UFC/mL',0.000, 10.000, 1, 'microbiologico'),
('Escherichia coli',       'UFC/mL',0.000, 0.000, 1, 'microbiologico'),
('Recuento aerobios mesófilos','UFC/mL',0.000,100000.000,0,'microbiologico'),
('Color',                  'escala',0.000, 5.000, 0, 'sensorial'),
('Olor',                   'escala',0.000, 5.000, 0, 'sensorial'),
('Sabor',                  'escala',0.000, 5.000, 0, 'sensorial'),
('Textura',                'escala',0.000, 5.000, 0, 'sensorial');

-- ── LOTES ────────────────────────────────────────────────────────────────────
INSERT INTO lotes (codigo_lote, producto_id, fecha_produccion, cantidad_kg, estado, observaciones) VALUES
('LOT-2026-001', 1, '2026-06-02', 850.00, 'liberado',          'Producción normal.'),
('LOT-2026-002', 2, '2026-06-05', 320.00, 'conforme',          ''),
('LOT-2026-003', 3, '2026-06-08', 210.50, 'no_conforme',       'Desviación de acidez detectada.'),
('LOT-2026-004', 1, '2026-06-10', 900.00, 'pendiente_control', ''),
('LOT-2026-005', 4, '2026-06-12', 150.00, 'en_proceso',        ''),
('LOT-2026-006', 5, '2026-06-15', 95.00,  'observado',         'Revisión de empaque.'),
('LOT-2026-007', 6, '2026-06-18', 60.00,  'liberado',          '');

-- ── CONTROLES DE CALIDAD ──────────────────────────────────────────────────────
INSERT INTO controles_calidad (lote_id, fecha_control, inspector, estado_control, observaciones) VALUES
(1, '2026-06-02 10:30:00', 'María Fernanda Ríos', 'conforme',    'Todos los parámetros dentro de rango.'),
(2, '2026-06-05 09:15:00', 'María Fernanda Ríos', 'conforme',    ''),
(3, '2026-06-08 11:00:00', 'María Fernanda Ríos', 'no_conforme', 'Acidez fuera de rango.'),
(7, '2026-06-18 08:45:00', 'María Fernanda Ríos', 'conforme',    '');

-- ── RESULTADOS POR PARÁMETRO ──────────────────────────────────────────────────
INSERT INTO resultados_parametros (control_id, parametro_id, valor_obtenido, conforme, observacion) VALUES
(1, 1, '6.65', 1, ''),
(1, 5, '3.2',  1, ''),
(1, 6, '4',    1, ''),
(2, 1, '6.70', 1, ''),
(2, 9, '4',    1, ''),
(3, 2, '0.22', 0, 'Por encima del máximo permitido.'),
(3, 6, '8',    1, ''),
(4, 1, '6.68', 1, '');

-- ── INCIDENCIAS ────────────────────────────────────────────────────────────────
INSERT INTO incidencias (lote_id, tipo, descripcion, parametro_id, responsable, fecha_limite, estado) VALUES
(3, 'no_conformidad',   'Acidez titulable fuera de especificación en control de rutina.', 2, 'María Fernanda Ríos', '2026-06-20', 'abierta'),
(6, 'desviacion_proceso','Empaque con sellado irregular detectado en línea de envasado.', NULL, 'Administrador del Sistema', '2026-06-22', 'en_seguimiento');

-- ── SECCIONES Y REQUISITOS BPM (60 puntos totales) ────────────────────────────
INSERT INTO bpm_secciones (codigo, nombre, orden) VALUES
('A', 'Infraestructura y Ambiente',        1),
('B', 'Equipos y Utensilios',              2),
('C', 'Personal e Higiene',                3),
('D', 'Control de Plagas',                 4),
('E', 'Documentación y Trazabilidad',      5);

INSERT INTO bpm_requisitos (seccion_id, numero, descripcion, puntaje) VALUES
(1, 'A1', 'Pisos, paredes y techos en buen estado y de fácil limpieza.', 4),
(1, 'A2', 'Ventilación e iluminación adecuadas en áreas de producción.', 4),
(1, 'A3', 'Servicios higiénicos separados del área de producción.', 4),
(2, 'B1', 'Equipos de acero inoxidable en contacto con el alimento.', 4),
(2, 'B2', 'Programa de mantenimiento preventivo vigente.', 4),
(2, 'B3', 'Utensilios almacenados correctamente tras la limpieza.', 4),
(3, 'C1', 'Personal cuenta con carné sanitario vigente.', 4),
(3, 'C2', 'Uso correcto de uniforme, cofia y mascarilla.', 4),
(3, 'C3', 'Registro de lavado de manos en puntos críticos.', 4),
(4, 'D1', 'Programa de control de plagas vigente y documentado.', 4),
(4, 'D2', 'Ausencia de evidencia de plagas en planta.', 4),
(4, 'D3', 'Barreras físicas (mallas, cortinas) en buen estado.', 4),
(5, 'E1', 'Registros de trazabilidad completos por lote.', 4),
(5, 'E2', 'Procedimientos operativos estandarizados (POE) actualizados.', 4),
(5, 'E3', 'Registro de capacitaciones del personal disponible.', 4);

-- ── AUDITORÍA BPM DE EJEMPLO (finalizada) ─────────────────────────────────────
INSERT INTO bpm_auditorias
    (codigo, responsable, telefono, email, motivo, fecha_auditoria, auditor,
     observaciones, estado, puntaje_obtenido, puntaje_no_aplica, porcentaje, calificativo)
VALUES
('BPM-2026-001', 'Administrador del Sistema', '999888777', 'admin@agrolac.pe',
 'Auditoría trimestral programada', '2026-05-15', 'María Fernanda Ríos',
 'Auditoría realizada sin observaciones críticas.', 'finalizada', 56, 0, 93.33, 'MUY BUENO');

INSERT INTO bpm_respuestas (auditoria_id, requisito_id, resultado, observacion)
SELECT 1, id, 'cumple', '' FROM bpm_requisitos WHERE id <= 14;
INSERT INTO bpm_respuestas (auditoria_id, requisito_id, resultado, observacion)
VALUES (1, 15, 'no_cumple', 'Falta actualizar registro de capacitación del último trimestre.');
