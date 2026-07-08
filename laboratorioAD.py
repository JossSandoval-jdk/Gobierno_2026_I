from bd import obtenerConexion


def listarLaboratorios():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, nombre FROM laboratorios WHERE activo = 1 ORDER BY nombre")
            return cur.fetchall()
    finally:
        conn.close()


def listarMuestrasPendientesLab():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT mc.*, ep.lote_id, l.codigo_lote, pr.nombre AS proceso_nombre,
                       lab.nombre AS laboratorio_nombre
                FROM muestras_calidad mc
                JOIN ejecuciones_proceso ep ON ep.id = mc.ejecucion_id
                JOIN lotes l ON l.id = ep.lote_id
                JOIN procesos pr ON pr.id = ep.proceso_id
                JOIN laboratorios lab ON lab.id = mc.laboratorio_id
                WHERE mc.enviada_laboratorio = 1 AND mc.resultado = 'pendiente'
                ORDER BY mc.fecha_envio_lab DESC
            """)
            return cur.fetchall()
    finally:
        conn.close()


def cerrarResultadoLaboratorio(muestra_id, resultado, fecha_resultado_lab):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, resultado, enviada_laboratorio FROM muestras_calidad WHERE id = %s", (muestra_id,))
            muestra = cur.fetchone()
            if not muestra:
                return {"error": "Muestra no encontrada", "status": 404}
            if not muestra['enviada_laboratorio']:
                return {"error": "La muestra no ha sido enviada al laboratorio", "status": 409}
            if muestra['resultado'] != 'pendiente':
                return {"error": "La muestra ya tiene un resultado registrado", "status": 409}

            cur.execute("""
                UPDATE muestras_calidad
                SET resultado=%s, fecha_resultado_lab=%s
                WHERE id=%s
            """, (resultado, fecha_resultado_lab, muestra_id))

            if resultado == 'no_conforme':
                cur.execute("""
                    SELECT 1 FROM incidencias
                    WHERE lote_id = (SELECT lote_id FROM ejecuciones_proceso ep
                                     JOIN muestras_calidad mc ON mc.ejecucion_id = ep.id
                                     WHERE mc.id = %s)
                    AND tipo = 'no_conformidad_laboratorio' AND estado = 'abierta'
                """, (muestra_id,))
                if not cur.fetchone():
                    cur.execute("""
                        INSERT INTO incidencias (lote_id, tipo, descripcion, responsable, estado)
                        SELECT ep.lote_id, 'no_conformidad_laboratorio',
                               CONCAT('Resultado de laboratorio no conforme en muestra ', %s),
                               'Inspector de Calidad', 'abierta'
                        FROM muestras_calidad mc JOIN ejecuciones_proceso ep ON ep.id = mc.ejecucion_id
                        WHERE mc.id = %s
                    """, (muestra_id, muestra_id))

                    cur.execute("""
                        INSERT INTO alertas (tipo, referencia_tabla, referencia_id, mensaje, nivel, estado, rol_destino)
                        VALUES ('lab_no_conforme', 'muestras_calidad', %s,
                                'Resultado de laboratorio NO CONFORME. Se generó incidencia automática.',
                                'critico', 'nueva', 'inspector')
                    """, (muestra_id,))

        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def subirDocumentoMuestra(muestra_id, tipo_documento, nombre_archivo, ruta_archivo, subido_por):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO muestra_documentos (muestra_id, tipo_documento, nombre_archivo, ruta_archivo, subido_por)
                VALUES (%s, %s, %s, %s, %s)
            """, (muestra_id, tipo_documento, nombre_archivo, ruta_archivo, subido_por))
            nuevo_id = cur.lastrowid
        conn.commit()
        return nuevo_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def listarDocumentosxMuestra(muestra_id):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT * FROM muestra_documentos WHERE muestra_id = %s ORDER BY fecha_subida DESC
            """, (muestra_id,))
            return cur.fetchall()
    finally:
        conn.close()
