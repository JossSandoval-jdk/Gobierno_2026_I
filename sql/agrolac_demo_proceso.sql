-- ════════════════════════════════════════════════════════════════════════════
--  AGROLAC · Sistema MEA01 — DEMO DEL PROCESO PRINCIPAL
--  Muestra el ciclo completo: verificación → proceso → muestras → informe
--  Incluye un proceso en estado 'pendiente_muestras_finales' para probar
--  el nuevo botón de solicitud de muestras finales.
--  REQUISITO: Ejecutar agrolac_complemento_final.sql primero.
-- ════════════════════════════════════════════════════════════════════════════

USE agrolac;

-- ── 1. PROCESO COMPLETO (finalizado) ─────────────────────────────────────
-- Lote 1 ya debería existir del seed base; si no, usa INSERT.
INSERT IGNORE INTO lotes (id, codigo_lote, producto_id, fecha_produccion, cantidad_kg, estado)
VALUES (100, 'LOT-2026-DEMO-01', 1, CURDATE(), 500.00, 'liberado');

-- Máquina (si no existe)
INSERT IGNORE INTO maquinas (id, codigo, nombre, tipo, ubicacion, estado)
VALUES (100, 'MAQ-DEMO-01', 'Línea de Envasado Demo', 'envasado', 'Planta Demo - Zona A', 'operativa');

-- Proceso (si no existe)
INSERT IGNORE INTO procesos (id, producto_id, nombre, descripcion, activo)
VALUES (100, 1, 'Envasado de Leche - Demo', 'Proceso demo para pruebas', 1);
INSERT IGNORE INTO proceso_maquinas (proceso_id, maquina_id) VALUES (100, 100);

-- Ejecución finalizada (ciclo completo)
INSERT IGNORE INTO ejecuciones_proceso
    (id, lote_id, proceso_id, maquina_id, responsable_produccion,
     turno, fecha_turno, verificacion_id, fecha_inicio, fecha_fin, estado)
VALUES
    (100, 100, 100, 100, 'Carlos Mendoza (supervisor)',
     'dia', CURDATE(), 100, DATE_SUB(NOW(), INTERVAL 4 HOUR), DATE_SUB(NOW(), INTERVAL 1 HOUR), 'finalizado');

-- Verificación aprobada
INSERT IGNORE INTO verificaciones_maquina
    (id, ejecucion_id, maquina_id, inspector, turno, fecha_turno,
     fecha_verificacion, resultado, observaciones)
VALUES
    (100, 100, 100, 'Lucía Ramírez (inspector)', 'dia', CURDATE(),
     DATE_SUB(NOW(), INTERVAL 5 HOUR), 'aprobada', 'Línea limpia, sensores calibrados.');

UPDATE ejecuciones_proceso SET verificacion_id = 100 WHERE id = 100;

-- Muestra durante
INSERT IGNORE INTO muestras_calidad
    (id, ejecucion_id, tipo_muestra, fecha_toma, tomada_por, resultado)
VALUES
    (100, 100, 'durante', DATE_SUB(NOW(), INTERVAL 3 HOUR), 'Ana Torres (asistente de calidad)', 'conforme');
INSERT IGNORE INTO muestra_parametros (muestra_id, parametro_id, valor_obtenido, conforme, observacion)
VALUES (100, 1, '3.8%', 1, 'Grasa dentro del rango');

-- Muestra final
INSERT IGNORE INTO muestras_calidad
    (id, ejecucion_id, tipo_muestra, fecha_toma, tomada_por, resultado)
VALUES
    (101, 100, 'final', DATE_SUB(NOW(), INTERVAL 2 HOUR), 'Ana Torres (asistente de calidad)', 'conforme');
INSERT IGNORE INTO muestra_parametros (muestra_id, parametro_id, valor_obtenido, conforme, observacion)
VALUES (101, 1, '3.9%', 1, 'Producto terminado conforme');

-- Informe de calidad
INSERT IGNORE INTO informes_calidad
    (id, ejecucion_id, elaborado_por, conclusion, cantidad_merma_kg, observaciones)
VALUES
    (100, 100, 'Lucía Ramírez (inspector)', 'aprobado_venta', 5.00,
     'Producto aprobado. Merma mínima por ajuste de máquina al inicio.');

-- ── 2. PROCESO EN PENDIENTE_MUESTRAS_FINALES ────────────────────────────
INSERT IGNORE INTO lotes (id, codigo_lote, producto_id, fecha_produccion, cantidad_kg, estado)
VALUES (101, 'LOT-2026-DEMO-02', 1, CURDATE(), 450.00, 'pendiente_control');

INSERT IGNORE INTO ejecuciones_proceso
    (id, lote_id, proceso_id, maquina_id, responsable_produccion,
     turno, fecha_turno, verificacion_id, fecha_inicio, estado)
VALUES
    (101, 101, 100, 100, 'Carlos Mendoza (supervisor)',
     'dia', CURDATE(), 101, DATE_SUB(NOW(), INTERVAL 2 HOUR), 'pendiente_muestras_finales');

INSERT IGNORE INTO verificaciones_maquina
    (id, ejecucion_id, maquina_id, inspector, turno, fecha_turno,
     fecha_verificacion, resultado, observaciones)
VALUES
    (101, 101, 100, 'Lucía Ramírez (inspector)', 'dia', CURDATE(),
     DATE_SUB(NOW(), INTERVAL 3 HOUR), 'aprobada', 'Equipo funcionando correctamente.');
UPDATE ejecuciones_proceso SET verificacion_id = 101 WHERE id = 101;

-- Muestra durante ya tomada
INSERT IGNORE INTO muestras_calidad
    (id, ejecucion_id, tipo_muestra, fecha_toma, tomada_por, resultado)
VALUES
    (102, 101, 'durante', DATE_SUB(NOW(), INTERVAL 1 HOUR), 'Ana Torres (asistente de calidad)', 'conforme');
INSERT IGNORE INTO muestra_parametros (muestra_id, parametro_id, valor_obtenido, conforme, observacion)
VALUES (102, 1, '4.0%', 1, 'Parámetros normales');

-- Alerta activa para inspector/asistente (simula la que crea el botón)
INSERT IGNORE INTO alertas (tipo, referencia_tabla, referencia_id, mensaje, nivel, estado, rol_destino)
VALUES ('muestras_finales', 'ejecuciones_proceso', 101,
        'El supervisor solicita muestras finales. Acérquese a la línea para tomar la muestra.',
        'advertencia', 'nueva', 'inspector');

-- ── 3. PROCESO EN EJECUCIÓN (en_proceso, listo para solicitar muestras) ──
INSERT IGNORE INTO lotes (id, codigo_lote, producto_id, fecha_produccion, cantidad_kg, estado)
VALUES (102, 'LOT-2026-DEMO-03', 2, CURDATE(), 300.00, 'pendiente_control');

INSERT IGNORE INTO ejecuciones_proceso
    (id, lote_id, proceso_id, maquina_id, responsable_produccion,
     turno, fecha_turno, verificacion_id, fecha_inicio, estado)
VALUES
    (102, 102, 100, 100, 'María López (supervisor)',
     'dia', CURDATE(), 102, NOW(), 'en_proceso');

INSERT IGNORE INTO verificaciones_maquina
    (id, ejecucion_id, maquina_id, inspector, turno, fecha_turno,
     fecha_verificacion, resultado, observaciones)
VALUES
    (102, 102, 100, 'Lucía Ramírez (inspector)', 'dia', CURDATE(),
     NOW(), 'aprobada', 'Verificación de rutina.');

UPDATE ejecuciones_proceso SET verificacion_id = 102 WHERE id = 102;

-- Muestra durante ya tomada
INSERT IGNORE INTO muestras_calidad
    (id, ejecucion_id, tipo_muestra, fecha_toma, tomada_por, resultado)
VALUES
    (103, 102, 'durante', NOW(), 'Ana Torres (asistente de calidad)', 'conforme');
INSERT IGNORE INTO muestra_parametros (muestra_id, parametro_id, valor_obtenido, conforme, observacion)
VALUES (103, 1, '4.1%', 1, 'Dentro de especificación');

-- ── 4. CONSULTA PARA VER EL ESTADO DEL PROCESO ──────────────────────────
-- SELECT 'RESUMEN DEL PROCESO PRINCIPAL' AS '';

SELECT
    e.id AS ejecucion_id,
    l.codigo_lote,
    p.nombre AS proceso,
    e.estado,
    e.responsable_produccion AS supervisor,
    e.fecha_inicio,
    e.fecha_fin,
    (SELECT COUNT(*) FROM muestras_calidad m WHERE m.ejecucion_id = e.id AND m.tipo_muestra = 'durante') AS muestras_durante,
    (SELECT COUNT(*) FROM muestras_calidad m WHERE m.ejecucion_id = e.id AND m.tipo_muestra = 'final') AS muestras_finales,
    CASE WHEN ic.id IS NOT NULL THEN CONCAT(ic.conclusion, ' (', ic.elaborado_por, ')') ELSE '—' END AS informe
FROM ejecuciones_proceso e
JOIN lotes l ON l.id = e.lote_id
JOIN procesos p ON p.id = e.proceso_id
LEFT JOIN informes_calidad ic ON ic.ejecucion_id = e.id
WHERE e.id IN (100, 101, 102)
ORDER BY e.id;
