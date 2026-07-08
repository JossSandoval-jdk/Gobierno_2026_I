from bd import obtenerConexion

REGLA_ETAPA = {'durante': ('en_proceso', 'empacando'), 'final': ('empacando', 'pendiente_muestras_finales')}


def listarMuestras(ejecucion_id=None):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            query = """
                SELECT mc.*, ep.lote_id, l.codigo_lote, pr.nombre AS proceso_nombre,
                       lab.nombre AS laboratorio_nombre
                FROM muestras_calidad mc
                JOIN ejecuciones_proceso ep ON ep.id = mc.ejecucion_id
                JOIN lotes l ON l.id = ep.lote_id
                JOIN procesos pr ON pr.id = ep.proceso_id
                LEFT JOIN laboratorios lab ON lab.id = mc.laboratorio_id
                WHERE 1=1
            """
            params = []
            if ejecucion_id:
                query += " AND mc.ejecucion_id = %s"
                params.append(ejecucion_id)
            query += " ORDER BY mc.fecha_toma DESC"
            cur.execute(query, params)
            return cur.fetchall()
    finally:
        conn.close()


def obtenerMuestraxID(muestra_id):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT mc.*, ep.lote_id, l.codigo_lote, pr.nombre AS proceso_nombre
                FROM muestras_calidad mc
                JOIN ejecuciones_proceso ep ON ep.id = mc.ejecucion_id
                JOIN lotes l ON l.id = ep.lote_id
                JOIN procesos pr ON pr.id = ep.proceso_id
                WHERE mc.id = %s
            """, (muestra_id,))
            return cur.fetchone()
    finally:
        conn.close()


def insertarMuestra(ejecucion_id, tipo_muestra, tomada_por, resultado='pendiente', observaciones=''):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT estado FROM ejecuciones_proceso WHERE id = %s", (ejecucion_id,))
            ej = cur.fetchone()
            if not ej:
                return {"error": "Ejecución no encontrada", "status": 404}

            permitidos = REGLA_ETAPA.get(tipo_muestra, ())
            if ej['estado'] not in permitidos:
                return {"error": f"Tipo de muestra '{tipo_muestra}' no permitido en etapa '{ej['estado']}'", "status": 409}

            cur.execute("""
                SELECT 1 FROM muestras_calidad WHERE ejecucion_id = %s AND tipo_muestra = %s
            """, (ejecucion_id, tipo_muestra))
            if cur.fetchone():
                return {"error": f"Ya existe una muestra tipo '{tipo_muestra}' para esta ejecución", "status": 409}

            cur.execute("""
                INSERT INTO muestras_calidad (ejecucion_id, tipo_muestra, fecha_toma, tomada_por, resultado, observaciones)
                VALUES (%s, %s, NOW(), %s, %s, %s)
            """, (ejecucion_id, tipo_muestra, tomada_por, resultado, observaciones))
            muestra_id = cur.lastrowid
        conn.commit()
        return {"id": muestra_id, "tipo_muestra": tipo_muestra, "resultado": resultado}
    except Exception as e:
        conn.rollback()
        raise
    finally:
        conn.close()


def registrarParametroMuestra(muestra_id, parametro_id, valor_obtenido, conforme, observacion=''):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO muestra_parametros (muestra_id, parametro_id, valor_obtenido, conforme, observacion)
                VALUES (%s, %s, %s, %s, %s)
            """, (muestra_id, parametro_id, valor_obtenido, 1 if conforme else 0, observacion))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def obtenerParametrosxMuestra(muestra_id):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT mp.*, pq.nombre AS parametro_nombre
                FROM muestra_parametros mp
                JOIN parametros_calidad pq ON pq.id = mp.parametro_id
                WHERE mp.muestra_id = %s
            """, (muestra_id,))
            return cur.fetchall()
    finally:
        conn.close()


def actualizarMuestra(muestra_id, resultado, observaciones=''):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, resultado, enviada_laboratorio FROM muestras_calidad WHERE id = %s", (muestra_id,))
            muestra = cur.fetchone()
            if not muestra:
                return {"error": "Muestra no encontrada", "status": 404}
            if muestra['enviada_laboratorio'] and muestra['resultado'] != 'pendiente':
                return {"error": "No se puede sobrescribir un resultado de laboratorio", "status": 409}
            cur.execute("""
                UPDATE muestras_calidad SET resultado=%s, observaciones=%s
                WHERE id=%s
            """, (resultado, observaciones, muestra_id))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def marcarEnvioLaboratorio(muestra_id, laboratorio_id):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE muestras_calidad
                SET enviada_laboratorio=1, laboratorio_id=%s, fecha_envio_lab=CURDATE()
                WHERE id=%s
            """, (laboratorio_id, muestra_id))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
