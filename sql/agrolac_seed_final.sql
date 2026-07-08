-- ════════════════════════════════════════════════════════════════════════════
--  AGROLAC · Sistema MEA01 — SEED DE PRUEBA (esquema final)
--  Usa variables de sesión, no asume ids fijos. Confirma antes de correr:
--  productos: 1=Leche Fresca Pasteurizada ... 5=Mantequilla
--  lotes: 1=LOT-2026-001 ... 5=LOT-2026-005
--  incidencias.tipo: 1=no_conformidad, 2=desviacion_proceso
-- ════════════════════════════════════════════════════════════════════════════

USE agrolac;

-- ── MÁQUINAS ─────────────────────────────────────────────────────────────────
INSERT INTO maquinas (codigo, nombre, tipo, ubicacion, estado)
VALUES ('MAQ-001', 'Envasadora Línea 1', 'envasado', 'Planta - Zona A', 'operativa');
SET @maq1 = LAST_INSERT_ID();

INSERT INTO maquinas (codigo, nombre, tipo, ubicacion, estado)
VALUES ('MAQ-002', 'Selladora Térmica', 'sellado', 'Planta - Zona A', 'operativa');
SET @maq2 = LAST_INSERT_ID();

-- ── PROCESO (producto_id = 1 → Leche Fresca Pasteurizada) ───────────────────
INSERT INTO procesos (producto_id, nombre, descripcion, activo)
VALUES (1, 'Envasado de leche', 'Proceso estándar de envasado para leche fresca pasteurizada', 1);
SET @proc1 = LAST_INSERT_ID();

INSERT INTO proceso_maquinas (proceso_id, maquina_id) VALUES
(@proc1, @maq1),
(@proc1, @maq2);

-- ── LABORATORIO (catálogo fijo) ──────────────────────────────────────────────
INSERT INTO laboratorios (nombre) VALUES ('Laboratorio SAC Norte');
SET @lab1 = LAST_INSERT_ID();

-- ── EJECUCIÓN 1 (lote 1 → LOT-2026-001), turno día ──────────────────────────
INSERT INTO ejecuciones_proceso
    (lote_id, proceso_id, maquina_id, responsable_produccion, turno, fecha_turno, fecha_inicio, estado)
VALUES
(1, @proc1, @maq1, 'Carlos Mendoza (supervisor)', 'dia', CURDATE(), NOW(), 'en_proceso');
SET @ep1 = LAST_INSERT_ID();

-- Verificación aprobada por Calidad (inspector)
INSERT INTO verificaciones_maquina
    (ejecucion_id, maquina_id, inspector, turno, fecha_turno, fecha_verificacion, resultado, observaciones)
VALUES
(@ep1, @maq1, 'Lucía Ramírez (inspector)', 'dia', CURDATE(), NOW(), 'aprobada', 'Máquina limpia y calibrada correctamente');
SET @vm1 = LAST_INSERT_ID();

UPDATE ejecuciones_proceso SET verificacion_id = @vm1 WHERE id = @ep1;

-- ── MUESTRA "DURANTE" (mientras el proceso corre) ───────────────────────────
INSERT INTO muestras_calidad (ejecucion_id, tipo_muestra, fecha_toma, tomada_por, resultado)
VALUES (@ep1, 'durante', NOW(), 'Ana Torres (asistente de calidad)', 'conforme');
SET @ms_durante = LAST_INSERT_ID();

INSERT INTO muestra_parametros (muestra_id, parametro_id, valor_obtenido, conforme, observacion) VALUES
(@ms_durante, 1, '4.2%', 1, 'Grasa dentro de rango'),
(@ms_durante, 2, '6.8 pH', 1, 'Acidez normal');
-- ^ AJUSTAR parametro_id según tu tabla parametros_calidad real

-- ── TRANSICIÓN A EMPACANDO (el proceso terminó, se está empacando) ──────────
UPDATE ejecuciones_proceso SET estado = 'empacando' WHERE id = @ep1;

-- ── MUESTRA "FINAL" (producto terminado, se manda a laboratorio) ───────────
INSERT INTO muestras_calidad
    (ejecucion_id, tipo_muestra, fecha_toma, tomada_por, enviada_laboratorio,
     laboratorio_id, fecha_envio_lab, fecha_resultado_lab, resultado)
VALUES
(@ep1, 'final', NOW(), 'Ana Torres (asistente de calidad)', 1, @lab1, CURDATE(), CURDATE(), 'conforme');
SET @ms_final = LAST_INSERT_ID();

INSERT INTO muestra_documentos (muestra_id, tipo_documento, nombre_archivo, ruta_archivo, subido_por)
VALUES (@ms_final, 'informe_laboratorio', 'informe_lab_final.pdf',
        'static/uploads/muestras/informe_lab_final.pdf', 'Lucía Ramírez (inspector)');

-- ── INFORME DE CALIDAD: aprobado con una pequeña merma parcial ──────────────
INSERT INTO informes_calidad
    (ejecucion_id, elaborado_por, conclusion, cantidad_merma_kg, observaciones)
VALUES
(@ep1, 'Lucía Ramírez (inspector)', 'aprobado_venta', 8.50,
 'Producto aprobado; 8.5 kg descartados por defecto de sellado en el arranque');

UPDATE ejecuciones_proceso SET estado = 'finalizado', fecha_fin = NOW() WHERE id = @ep1;

-- ── EJEMPLO DE BLOQUEO + CANCELACIÓN (un solo proceso activo a la vez) ─────
-- Se intenta iniciar un segundo proceso mientras el anterior seguía activo;
-- en la app esto lo bloquea el backend ANTES de llegar a este INSERT. Aquí
-- se simula ya cancelado, usando incidencia_id = 1 como motivo.
INSERT INTO ejecuciones_proceso
    (lote_id, proceso_id, maquina_id, responsable_produccion, turno, fecha_turno,
     incidencia_cancelacion_id, fecha_inicio, fecha_fin, estado)
VALUES
(2, @proc1, @maq1, 'Carlos Mendoza (supervisor)', 'dia', CURDATE(), 1, NOW(), NOW(), 'cancelado');

-- ── ALERTA de ejemplo (muestra no conforme, informativo) ───────────────────
INSERT INTO alertas (tipo, referencia_tabla, referencia_id, mensaje, nivel, estado, rol_destino)
VALUES ('muestra_pendiente', 'muestras_calidad', @ms_durante,
        'Ejemplo de alerta informativa para pruebas de UI', 'info', 'nueva', 'inspector');

-- ── DECISIÓN DE GERENCIA de ejemplo (incidencia 1, sin resolver aún) ───────
INSERT INTO decisiones_gerencia (incidencia_id, escalado_por)
VALUES (1, 'Lucía Ramírez (inspector)');
