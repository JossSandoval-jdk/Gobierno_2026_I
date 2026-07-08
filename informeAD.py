from bd import obtenerConexion


def generarInforme(ejecucion_id, elaborado_por, conclusion,
                   cantidad_merma_kg=None, observaciones=''):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT estado FROM ejecuciones_proceso WHERE id = %s", (ejecucion_id,))
            ej = cur.fetchone()
            if not ej:
                return {"error": "Ejecución no encontrada", "status": 404}
            if ej['estado'] not in ('empacando', 'pendiente_muestras_finales'):
                return {"error": "La ejecución debe estar en estado 'empacando' o 'pendiente_muestras_finales'", "status": 409}

            cur.execute("""
                SELECT COUNT(*) AS cnt FROM muestras_calidad
                WHERE ejecucion_id = %s AND tipo_muestra = 'durante' AND resultado != 'pendiente'
            """, (ejecucion_id,))
            durante = cur.fetchone()['cnt']

            cur.execute("""
                SELECT COUNT(*) AS cnt FROM muestras_calidad
                WHERE ejecucion_id = %s AND tipo_muestra = 'final' AND resultado != 'pendiente'
            """, (ejecucion_id,))
            final = cur.fetchone()['cnt']

            if durante < 1 or final < 1:
                return {"error": "Se requiere al menos 1 muestra 'durante' y 1 'final' con resultado", "status": 409}

            cur.execute("""
                INSERT INTO informes_calidad (ejecucion_id, elaborado_por, conclusion,
                                             cantidad_merma_kg, observaciones)
                VALUES (%s, %s, %s, %s, %s)
            """, (ejecucion_id, elaborado_por, conclusion,
                  cantidad_merma_kg, observaciones))
            informe_id = cur.lastrowid

            estado_lote = {
                'aprobado_venta': 'liberado',
                'reproceso': 'observado',
                'merma': 'no_conforme'
            }.get(conclusion, 'en_proceso')

            cur.execute("""
                UPDATE ejecuciones_proceso
                SET estado = 'finalizado', fecha_fin = NOW()
                WHERE id = %s
            """, (ejecucion_id,))

            cur.execute("""
                UPDATE lotes SET estado = %s
                WHERE id = (SELECT lote_id FROM ejecuciones_proceso WHERE id = %s)
            """, (estado_lote, ejecucion_id))

        conn.commit()
        return {"id": informe_id, "estado_lote": estado_lote}
    except Exception as e:
        conn.rollback()
        raise
    finally:
        conn.close()


def obtenerInformes(ejecucion_id=None):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            if ejecucion_id:
                cur.execute("""
                    SELECT ic.*, l.codigo_lote, p.nombre AS proceso_nombre
                    FROM informes_calidad ic
                    JOIN ejecuciones_proceso ep ON ep.id = ic.ejecucion_id
                    JOIN lotes l ON l.id = ep.lote_id
                    JOIN procesos p ON p.id = ep.proceso_id
                    WHERE ic.ejecucion_id = %s
                """, (ejecucion_id,))
            else:
                cur.execute("""
                    SELECT ic.*, l.codigo_lote, p.nombre AS proceso_nombre
                    FROM informes_calidad ic
                    JOIN ejecuciones_proceso ep ON ep.id = ic.ejecucion_id
                    JOIN lotes l ON l.id = ep.lote_id
                    JOIN procesos p ON p.id = ep.proceso_id
                    ORDER BY ic.fecha_informe DESC
                """)
            return cur.fetchall()
    finally:
        conn.close()
