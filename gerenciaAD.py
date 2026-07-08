from bd import obtenerConexion


def escalarIncidencia(incidencia_id, escalado_por):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, estado FROM incidencias WHERE id = %s", (incidencia_id,))
            inc = cur.fetchone()
            if not inc:
                return {"error": "Incidencia no encontrada", "status": 404}
            if inc['estado'] == 'cerrada':
                return {"error": "No se puede escalar una incidencia cerrada", "status": 409}

            cur.execute("SELECT 1 FROM decisiones_gerencia WHERE incidencia_id = %s AND fecha_decision IS NULL", (incidencia_id,))
            if cur.fetchone():
                return {"error": "La incidencia ya fue escalada y está pendiente de decisión", "status": 409}

            cur.execute("""
                INSERT INTO decisiones_gerencia (incidencia_id, escalado_por)
                VALUES (%s, %s)
            """, (incidencia_id, escalado_por))
            dg_id = cur.lastrowid

            cur.execute("""
                INSERT INTO alertas (tipo, referencia_tabla, referencia_id, mensaje, nivel, estado, rol_destino)
                VALUES ('incidencia_escalada', 'incidencias', %s,
                        'Se requiere tu decisión sobre una incidencia escalada.',
                        'critico', 'nueva', 'gerente_general')
            """, (incidencia_id,))

        conn.commit()
        return {"id": dg_id}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def decidirIncidencia(dg_id, gerente, decision, accion_autorizada=''):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE decisiones_gerencia
                SET gerente=%s, decision=%s, accion_autorizada=%s, fecha_decision=NOW()
                WHERE id=%s
            """, (gerente, decision, accion_autorizada, dg_id))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def obtenerDecisionesPendientes():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT dg.*, i.tipo AS incidencia_tipo, i.descripcion,
                       l.codigo_lote
                FROM decisiones_gerencia dg
                JOIN incidencias i ON i.id = dg.incidencia_id
                JOIN lotes l ON l.id = i.lote_id
                WHERE dg.fecha_decision IS NULL
                ORDER BY dg.fecha_escalamiento DESC
            """)
            return cur.fetchall()
    finally:
        conn.close()


def panelGerencia():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT e.*, l.codigo_lote, p.nombre AS proceso_nombre,
                       m.nombre AS maquina_nombre
                FROM ejecuciones_proceso e
                JOIN lotes l ON l.id = e.lote_id
                JOIN procesos p ON p.id = e.proceso_id
                JOIN maquinas m ON m.id = e.maquina_id
                WHERE e.estado IN ('pendiente_verificacion_maquina', 'en_proceso', 'empacando')
                ORDER BY e.creado_en DESC
            """)
            activas = cur.fetchall()

            cur.execute("""
                SELECT * FROM alertas
                WHERE rol_destino = 'gerente_general' AND estado = 'nueva'
                ORDER BY creado_en DESC
            """)
            alertas = cur.fetchall()

            pendientes = obtenerDecisionesPendientes()

        return {"ejecuciones_activas": activas, "alertas": alertas, "decisiones_pendientes": pendientes}
    finally:
        conn.close()
