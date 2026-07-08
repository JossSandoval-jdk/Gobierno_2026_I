from bd import obtenerConexion

class Incidencia:
    def __init__(self, id, lote_id, tipo, descripcion,
                 parametro_id=None, responsable='', fecha_limite=None):
        self.id            = id
        self.lote_id       = lote_id
        self.tipo          = tipo
        self.descripcion   = descripcion
        self.parametro_id  = parametro_id
        self.responsable   = responsable
        self.fecha_limite  = fecha_limite


def listarIncidencias(estado=None):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            query = """
                SELECT i.id, i.tipo, i.descripcion, i.estado,
                       i.responsable, i.fecha_limite, i.creado_en,
                       l.codigo_lote, p.nombre AS producto,
                       pq.nombre AS parametro
                FROM incidencias i
                JOIN lotes l ON i.lote_id = l.id
                JOIN productos p ON l.producto_id = p.id
                LEFT JOIN parametros_calidad pq ON i.parametro_id = pq.id
                WHERE 1=1
            """
            params = []
            if estado:
                query += " AND i.estado = %s"
                params.append(estado)
            query += " ORDER BY i.creado_en DESC"
            cur.execute(query, params)
            return cur.fetchall()
    finally:
        conn.close()


def insertarIncidencia(obj: Incidencia):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO incidencias
                    (lote_id, tipo, descripcion, parametro_id, responsable, fecha_limite)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (obj.lote_id, obj.tipo, obj.descripcion,
                  obj.parametro_id or None, obj.responsable,
                  obj.fecha_limite or None))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def cerrarIncidencia(inc_id, accion_tomada):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE incidencias
                SET estado='cerrada', accion_tomada=%s, fecha_cierre=CURDATE()
                WHERE id=%s
            """, (accion_tomada, inc_id))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def listarLotesTodos():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT l.id, l.codigo_lote, p.nombre AS producto
                FROM lotes l JOIN productos p ON l.producto_id = p.id
                ORDER BY l.fecha_produccion DESC
            """)
            return cur.fetchall()
    finally:
        conn.close()


def listarParametrosTodos():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, nombre FROM parametros_calidad WHERE activo=1 ORDER BY nombre")
            return cur.fetchall()
    finally:
        conn.close()
