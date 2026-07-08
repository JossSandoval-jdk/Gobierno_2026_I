from bd import obtenerConexion


def listarAlertas(rol=None, estado=None, nivel=None):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            query = "SELECT * FROM alertas WHERE 1=1"
            params = []
            if rol:
                query += " AND rol_destino = %s"
                params.append(rol)
            if estado:
                query += " AND estado = %s"
                params.append(estado)
            if nivel:
                query += " AND nivel = %s"
                params.append(nivel)
            query += " ORDER BY creado_en DESC"
            cur.execute(query, params)
            return cur.fetchall()
    finally:
        conn.close()


def obtenerAlerta(alerta_id):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM alertas WHERE id = %s", (alerta_id,))
            return cur.fetchone()
    finally:
        conn.close()


def actualizarEstadoAlerta(alerta_id, estado):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            if estado == 'resuelta':
                cur.execute("""
                    UPDATE alertas SET estado=%s, resuelto_en=NOW() WHERE id=%s
                """, (estado, alerta_id))
            else:
                cur.execute("""
                    UPDATE alertas SET estado=%s WHERE id=%s
                """, (estado, alerta_id))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
