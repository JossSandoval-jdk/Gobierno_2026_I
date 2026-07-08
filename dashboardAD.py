from bd import obtenerConexion

def obtenerKPIsGenerales():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(DISTINCT l.id) AS total_lotes,
                       SUM(CASE WHEN l.estado IN ('conforme','liberado') THEN 1 ELSE 0 END) AS lotes_conformes,
                       SUM(CASE WHEN l.estado IN ('no_conforme', 'observado') THEN 1 ELSE 0 END) AS lotes_nc,
                       SUM(CASE WHEN l.estado IN ('pendiente_control', 'en_proceso') THEN 1 ELSE 0 END) AS pendientes
                FROM lotes l
            """)
            return cur.fetchone()
    finally:
        conn.close()


def obtenerKPIControles():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*) AS total,
                       SUM(CASE WHEN estado_control='conforme'    THEN 1 ELSE 0 END) AS conformes,
                       SUM(CASE WHEN estado_control='no_conforme' THEN 1 ELSE 0 END) AS no_conformes
                FROM controles_calidad
            """)
            return cur.fetchone()
    finally:
        conn.close()


def obtenerIncidenciasAbiertas():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*) AS abiertas FROM incidencias
                WHERE estado IN ('abierta','en_seguimiento')
            """)
            return cur.fetchone()['abiertas']
    finally:
        conn.close()


def obtenerUltimosLotes(limite=5):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT l.id, l.codigo_lote, p.nombre AS producto,
                       l.fecha_produccion, l.estado
                FROM lotes l JOIN productos p ON l.producto_id = p.id
                ORDER BY l.creado_en DESC LIMIT %s
            """, (limite,))
            return cur.fetchall()
    finally:
        conn.close()


def obtenerTendenciaMensual():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT mes, total_controles, controles_conformes, pct_conformidad
                FROM v_kpi_mensual ORDER BY mes DESC LIMIT 6
            """)
            rows = cur.fetchall()
            rows.reverse()
            return rows
    finally:
        conn.close()


def obtenerDistribucionEstados():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT estado, COUNT(*) AS cantidad FROM lotes GROUP BY estado")
            return cur.fetchall()
    finally:
        conn.close()


def obtenerParametrosNC():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT pq.nombre, COUNT(*) AS total_nc
                FROM resultados_parametros rp
                JOIN parametros_calidad pq ON rp.parametro_id = pq.id
                WHERE rp.conforme = 0
                GROUP BY pq.nombre ORDER BY total_nc DESC LIMIT 6
            """)
            return cur.fetchall()
    finally:
        conn.close()


def obtenerStatsTrazabilidad():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*) AS total_lotes,
                       SUM(CASE WHEN n_controles > 0 AND COALESCE(incidencias_abiertas, 0) = 0
                           THEN 1 ELSE 0 END) AS trazabilidad_completa,
                       SUM(CASE WHEN n_controles > 0 THEN 1 ELSE 0 END) AS con_control,
                       SUM(CASE WHEN COALESCE(incidencias_abiertas, 0) > 0
                           THEN 1 ELSE 0 END) AS con_incidencias
                FROM v_trazabilidad_lotes
            """)
            return cur.fetchone()
    finally:
        conn.close()


def obtenerTrazabilidad(page=1, per_page=50):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS total FROM v_trazabilidad_lotes")
            total = cur.fetchone()['total']
            offset = (page - 1) * per_page
            cur.execute("""
                SELECT * FROM v_trazabilidad_lotes
                ORDER BY fecha_produccion DESC LIMIT %s OFFSET %s
            """, (per_page, offset))
            rows = cur.fetchall()
            return rows, total
    finally:
        conn.close()
