from bd import obtenerConexion

class Lote:
    def __init__(self, id, codigo_lote, producto_id, fecha_produccion,
                 cantidad_kg, estado='en_proceso', observaciones=''):
        self.id               = id
        self.codigo_lote      = codigo_lote
        self.producto_id      = producto_id
        self.fecha_produccion = fecha_produccion
        self.cantidad_kg      = cantidad_kg
        self.estado           = estado
        self.observaciones    = observaciones


def listarLotes(estado=None, producto=None):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            query = """
                SELECT l.id, l.codigo_lote, p.nombre AS producto, p.categoria,
                       l.fecha_produccion, l.cantidad_kg, l.estado,
                       COUNT(cc.id) AS n_controles
                FROM lotes l
                JOIN productos p ON l.producto_id = p.id
                LEFT JOIN controles_calidad cc ON cc.lote_id = l.id
                WHERE 1=1
            """
            params = []
            if estado:
                query += " AND l.estado = %s"
                params.append(estado)
            if producto:
                query += " AND p.nombre LIKE %s"
                params.append(f'%{producto}%')
            query += " GROUP BY l.id ORDER BY l.fecha_produccion DESC"
            cur.execute(query, params)
            return cur.fetchall()
    finally:
        conn.close()


def obtenerLotexID(lote_id):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT l.*, p.nombre AS producto, p.categoria
                FROM lotes l JOIN productos p ON l.producto_id = p.id
                WHERE l.id = %s
            """, (lote_id,))
            return cur.fetchone()
    finally:
        conn.close()


def insertarLote(obj: Lote):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO lotes (codigo_lote, producto_id, fecha_produccion,
                                   cantidad_kg, observaciones)
                VALUES (%s, %s, %s, %s, %s)
            """, (obj.codigo_lote, obj.producto_id, obj.fecha_produccion,
                  obj.cantidad_kg, obj.observaciones))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


TRANSICIONES_LOTE = {
    'pendiente_control': ('en_proceso', 'conforme', 'no_conforme', 'observado'),
    'en_proceso':        ('conforme', 'no_conforme', 'observado'),
    'conforme':          ('liberado', 'observado', 'no_conforme'),
    'no_conforme':       ('observado',),
    'observado':         ('en_proceso', 'conforme', 'no_conforme'),
    'liberado':          (),
}

def actualizarEstadoLote(lote_id, nuevo_estado):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT estado FROM lotes WHERE id=%s", (lote_id,))
            lote = cur.fetchone()
            if not lote:
                return False
            actual = lote['estado']
            permitidos = TRANSICIONES_LOTE.get(actual, ())
            if nuevo_estado not in permitidos:
                return False
            cur.execute("UPDATE lotes SET estado=%s WHERE id=%s",
                        (nuevo_estado, lote_id))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def contarLotes():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*)+1 AS n FROM lotes")
            return cur.fetchone()['n']
    finally:
        conn.close()


def listarProductos():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, nombre, categoria FROM productos WHERE activo=1 ORDER BY nombre")
            return cur.fetchall()
    finally:
        conn.close()


def listarControlesxLote(lote_id):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT cc.*, COUNT(rp.id) AS n_params,
                       SUM(CASE WHEN rp.conforme=0 THEN 1 ELSE 0 END) AS n_nc
                FROM controles_calidad cc
                LEFT JOIN resultados_parametros rp ON rp.control_id = cc.id
                WHERE cc.lote_id = %s
                GROUP BY cc.id ORDER BY cc.fecha_control DESC
            """, (lote_id,))
            return cur.fetchall()
    finally:
        conn.close()


def listarIncidenciasxLote(lote_id):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT i.*, pq.nombre AS parametro
                FROM incidencias i
                LEFT JOIN parametros_calidad pq ON i.parametro_id = pq.id
                WHERE i.lote_id = %s ORDER BY i.creado_en DESC
            """, (lote_id,))
            return cur.fetchall()
    finally:
        conn.close()


def trazabilidadEventosTodos():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT l.codigo_lote, 'ejecucion_creada' AS evento, e.creado_en AS fecha
                FROM ejecuciones_proceso e JOIN lotes l ON l.id = e.lote_id
                UNION ALL
                SELECT l.codigo_lote, CONCAT('verificacion_', vm.resultado), vm.fecha_verificacion
                FROM verificaciones_maquina vm
                JOIN ejecuciones_proceso ep ON ep.id = vm.ejecucion_id
                JOIN lotes l ON l.id = ep.lote_id
                UNION ALL
                SELECT l.codigo_lote, CONCAT('muestra_', mc.tipo_muestra), mc.fecha_toma
                FROM muestras_calidad mc
                JOIN ejecuciones_proceso ep ON ep.id = mc.ejecucion_id
                JOIN lotes l ON l.id = ep.lote_id
                UNION ALL
                SELECT l.codigo_lote, CONCAT('informe_', ic.conclusion), ic.fecha_informe
                FROM informes_calidad ic
                JOIN ejecuciones_proceso ep ON ep.id = ic.ejecucion_id
                JOIN lotes l ON l.id = ep.lote_id
                ORDER BY fecha
            """)
            return cur.fetchall()
    finally:
        conn.close()


def trazabilidadEventos(lote_id):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT 'ejecucion_creada' AS evento, creado_en AS fecha, proceso_id AS ref
                FROM ejecuciones_proceso WHERE lote_id = %s
                UNION ALL
                SELECT CONCAT('verificacion_', vm.resultado), vm.fecha_verificacion, vm.id
                FROM verificaciones_maquina vm JOIN ejecuciones_proceso ep ON ep.id = vm.ejecucion_id
                WHERE ep.lote_id = %s
                UNION ALL
                SELECT CONCAT('muestra_', tipo_muestra), fecha_toma, id
                FROM muestras_calidad mc JOIN ejecuciones_proceso ep ON ep.id = mc.ejecucion_id
                WHERE ep.lote_id = %s
                UNION ALL
                SELECT CONCAT('informe_', conclusion), fecha_informe, id
                FROM informes_calidad ic JOIN ejecuciones_proceso ep ON ep.id = ic.ejecucion_id
                WHERE ep.lote_id = %s
                ORDER BY fecha
            """, (lote_id, lote_id, lote_id, lote_id))
            return cur.fetchall()
    finally:
        conn.close()
