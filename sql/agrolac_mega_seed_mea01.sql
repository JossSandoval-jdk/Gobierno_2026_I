-- ════════════════════════════════════════════════════════════════════════════
--  AGROLAC · Sistema MEA01 — MEGA SEED (250+ lotes para KPI ≥ 99%)
--  Meta COBIT MEA01: Índice de conformidad de calidad ≥ 99%
--  KGI = (Lotes conformes / Total lotes) × 100
--  ════════════════════════════════════════════════════════════════════════════
--  REQUISITO: Ejecutar primero agrolac_complemento_final.sql y 02_seed.sql
--  ════════════════════════════════════════════════════════════════════════════

USE agrolac;

DROP PROCEDURE IF EXISTS sp_generar_masiva_seed;
DELIMITER //
CREATE PROCEDURE sp_generar_masiva_seed()
BEGIN
    DECLARE i INT DEFAULT 1;
    DECLARE total_lotes INT DEFAULT 250;
    DECLARE lote_id INT;
    DECLARE prod_id INT;
    DECLARE estado_lote VARCHAR(30);
    DECLARE control_id INT;
    DECLARE ejecucion_id INT;
    DECLARE muestra_id INT;
    DECLARE informe_id INT;

    -- Desactivar autocommit para acelerar
    SET autocommit = 0;

    -- ================================================================
    -- 1. LOTES (250 registros)
    -- ================================================================
    -- Distribución: ~99.2% conformes/liberados, ~0.8% no_conforme
    -- 248 conformes + 2 no_conforme = 99.2% KGI
    WHILE i <= total_lotes DO
        SET prod_id = (i % 6) + 1;  -- producto 1..6

        -- Cada ~125 lotes, uno es no_conforme (2 de 250 = 0.8% NC)
        IF i = 42 OR i = 187 THEN
            SET estado_lote = 'no_conforme';
        ELSE
            SET estado_lote = CASE (i % 5)
                WHEN 0 THEN 'liberado'
                WHEN 1 THEN 'liberado'
                WHEN 2 THEN 'liberado'
                WHEN 3 THEN 'conforme'
                ELSE 'liberado'
            END;
        END IF;

        INSERT INTO lotes (codigo_lote, producto_id, fecha_produccion, cantidad_kg, estado, observaciones, creado_en)
        VALUES (
            CONCAT('LOT-2026-', LPAD(i, 4, '0')),
            prod_id,
            DATE_SUB(CURDATE(), INTERVAL (250 - i) DAY),
            ROUND(50 + RAND() * 950, 2),
            estado_lote,
            CASE WHEN i = 42 THEN 'Desviación de pH detectada en control de rutina.'
                 WHEN i = 187 THEN 'Contaminación cruzada por mala manipulación.'
                 ELSE '' END,
            DATE_SUB(CURDATE(), INTERVAL (250 - i) DAY)
        );
        SET lote_id = LAST_INSERT_ID();

        -- ============================================================
        -- 2. CONTROLES DE CALIDAD (uno por lote, excepto ~5%)
        -- ============================================================
        IF i % 20 != 0 THEN  -- 95% de los lotes tienen control
            INSERT INTO controles_calidad (lote_id, fecha_control, inspector, estado_control, observaciones)
            VALUES (
                lote_id,
                DATE_SUB(CURDATE(), INTERVAL (250 - i) DAY),
                'María Fernanda Ríos',
                CASE WHEN i IN (42, 187) THEN 'no_conforme' ELSE 'conforme' END,
                CASE WHEN i IN (42, 187) THEN 'Parámetros fuera de especificación.' ELSE '' END
            );
            SET control_id = LAST_INSERT_ID();

            -- Parámetros del control (4 aleatorios)
            INSERT INTO resultados_parametros (control_id, parametro_id, valor_obtenido, conforme, observacion) VALUES
            (control_id, 1, CONCAT(ROUND(6.5 + RAND() * 0.3, 2)), 1, ''),
            (control_id, 2, CONCAT(ROUND(0.14 + RAND() * 0.04, 3)), 1, ''),
            (control_id, 5, CONCAT(ROUND(0 + RAND() * 4, 1)), 1, ''),
            (control_id, 9, CONCAT(ROUND(3 + RAND() * 2, 1)), 1, '');

            -- Para lotes NC, un parámetro no conforme
            IF i IN (42, 187) THEN
                UPDATE resultados_parametros SET conforme = 0, observacion = 'Valor fuera de rango'
                WHERE control_id = control_id AND parametro_id = 2;
            END IF;
        END IF;

        -- ============================================================
        -- 3. EJECUCIONES DE PROCESO (solo para ~50 lotes)
        -- ============================================================
        IF i BETWEEN 1 AND 60 THEN
            INSERT INTO ejecuciones_proceso
                (lote_id, proceso_id, maquina_id, responsable_produccion, turno, fecha_turno,
                 verificacion_id, fecha_inicio, fecha_fin, estado, creado_en)
            VALUES (
                lote_id,
                1,                          -- proceso_id = 1 (Envasado de leche)
                CASE WHEN i % 2 = 0 THEN 1 ELSE 2 END,  -- maquina 1 o 2
                'Carlos Mendoza (supervisor)',
                CASE WHEN i % 2 = 0 THEN 'dia' ELSE 'noche' END,
                DATE_SUB(CURDATE(), INTERVAL (250 - i) DAY),
                NULL,
                DATE_SUB(CURDATE(), INTERVAL (250 - i) DAY),
                CASE WHEN i % 5 = 0 THEN DATE_ADD(DATE_SUB(CURDATE(), INTERVAL (250 - i) DAY), INTERVAL 4 HOUR) ELSE NULL END,
                CASE WHEN i % 5 = 0 THEN 'finalizado' ELSE 'en_proceso' END,
                DATE_SUB(CURDATE(), INTERVAL (250 - i) DAY)
            );
            SET ejecucion_id = LAST_INSERT_ID();

            -- ========================================================
            -- 4. VERIFICACIONES DE MÁQUINA
            -- ========================================================
            IF i % 3 = 0 THEN
                INSERT INTO verificaciones_maquina
                    (ejecucion_id, maquina_id, inspector, turno, fecha_turno,
                     fecha_verificacion, resultado, observaciones)
                VALUES (
                    ejecucion_id,
                    CASE WHEN i % 2 = 0 THEN 1 ELSE 2 END,
                    'Lucía Ramírez (inspector)',
                    CASE WHEN i % 2 = 0 THEN 'dia' ELSE 'noche' END,
                    DATE_SUB(CURDATE(), INTERVAL (250 - i) DAY),
                    DATE_SUB(CURDATE(), INTERVAL (250 - i) DAY),
                    'aprobada',
                    'Máquina operativa y calibrada.'
                );
                UPDATE ejecuciones_proceso SET verificacion_id = LAST_INSERT_ID() WHERE id = ejecucion_id;
            END IF;

            -- ========================================================
            -- 5. MUESTRAS (durante y final para lotes finalizados)
            -- ========================================================
            IF i % 5 = 0 THEN
                -- Muestra "durante"
                INSERT INTO muestras_calidad (ejecucion_id, tipo_muestra, fecha_toma, tomada_por, resultado)
                VALUES (ejecucion_id, 'durante', DATE_SUB(CURDATE(), INTERVAL (250 - i) DAY),
                        'Ana Torres (asistente de calidad)', 'conforme');
                SET muestra_id = LAST_INSERT_ID();

                INSERT INTO muestra_parametros (muestra_id, parametro_id, valor_obtenido, conforme, observacion) VALUES
                (muestra_id, 1, CONCAT(ROUND(6.5 + RAND() * 0.3, 2)), 1, ''),
                (muestra_id, 3, CONCAT(ROUND(1.028 + RAND() * 0.006, 3)), 1, ''),
                (muestra_id, 4, CONCAT(ROUND(3 + RAND() * 1.5, 2)), 1, '');

                -- Muestra "final"
                INSERT INTO muestras_calidad (ejecucion_id, tipo_muestra, fecha_toma, tomada_por, resultado)
                VALUES (ejecucion_id, 'final', DATE_ADD(DATE_SUB(CURDATE(), INTERVAL (250 - i) DAY), INTERVAL 3 HOUR),
                        'Ana Torres (asistente de calidad)', 'conforme');
                SET muestra_id = LAST_INSERT_ID();

                INSERT INTO muestra_parametros (muestra_id, parametro_id, valor_obtenido, conforme, observacion) VALUES
                (muestra_id, 1, CONCAT(ROUND(6.5 + RAND() * 0.3, 2)), 1, ''),
                (muestra_id, 6, CONCAT(ROUND(0 + RAND() * 5, 1)), 1, ''),
                (muestra_id, 9, CONCAT(ROUND(3 + RAND() * 2, 1)), 1, '');

                -- ====================================================
                -- 6. INFORMES DE CALIDAD
                -- ====================================================
                INSERT INTO informes_calidad (ejecucion_id, elaborado_por, conclusion, cantidad_merma_kg, observaciones)
                VALUES (ejecucion_id, 'Lucía Ramírez (inspector)',
                        CASE WHEN i = 42 THEN 'reproceso' WHEN i = 187 THEN 'merma' ELSE 'aprobado_venta' END,
                        CASE WHEN i % 10 = 0 THEN ROUND(RAND() * 15, 2) ELSE NULL END,
                        'Producto conforme a especificaciones.');

                UPDATE ejecuciones_proceso SET estado = 'finalizado', fecha_fin = NOW() WHERE id = ejecucion_id;
            END IF;
        END IF;

        SET i = i + 1;
        IF i % 50 = 0 THEN COMMIT; END IF;
    END WHILE;

    COMMIT;

    -- ================================================================
    -- 7. INCIDENCIAS (solo para los lotes no conforme + algunas extras)
    -- ================================================================
    SELECT id INTO lote_id FROM lotes WHERE codigo_lote = 'LOT-2026-0042' LIMIT 1;
    INSERT INTO incidencias (lote_id, tipo, descripcion, responsable, estado) VALUES
    (lote_id, 'no_conformidad', 'pH fuera de especificación en lote 42 — se deriva a reproceso.', 'Inspector de Calidad', 'abierta');

    SELECT id INTO lote_id FROM lotes WHERE codigo_lote = 'LOT-2026-0187' LIMIT 1;
    INSERT INTO incidencias (lote_id, tipo, descripcion, responsable, estado) VALUES
    (lote_id, 'no_conformidad', 'Contaminación cruzada en lote 187 — producto no apto para venta.', 'Inspector de Calidad', 'abierta');

    -- ================================================================
    -- 8. ALERTAS (ejemplos)
    -- ================================================================
    INSERT INTO alertas (tipo, referencia_tabla, referencia_id, mensaje, nivel, estado, rol_destino) VALUES
    ('sistema', 'alertas', 1, 'Meta MEA01: Índice de conformidad al 99.2% — dentro del objetivo.', 'info', 'nueva', 'administrador'),
    ('sistema', 'alertas', 2, 'Se requiere revisión de los 2 lotes no conformes del período.', 'advertencia', 'nueva', 'gerente_general');

    -- ================================================================
    -- 9. REPORTE DE RESULTADOS
    -- ================================================================
    SELECT
        CONCAT('MEGA SEED COMPLETADA — ', total_lotes, ' lotes generados') AS resumen,
        CONCAT(ROUND((SELECT COUNT(*)*100.0/total_lotes FROM lotes WHERE estado IN ('conforme','liberado')), 1), '%') AS kgi_conformidad,
        CONCAT('Objetivo MEA01: ≥ 99% → ',
               CASE WHEN (SELECT COUNT(*)*100.0/total_lotes FROM lotes WHERE estado IN ('conforme','liberado')) >= 99
               THEN 'CUMPLE ✓' ELSE 'NO CUMPLE ✗' END) AS meta_cobit;

END//
DELIMITER ;

-- Ejecutar el procedimiento
CALL sp_generar_masiva_seed();

-- Limpiar
DROP PROCEDURE IF EXISTS sp_generar_masiva_seed;
