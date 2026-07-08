from bd import obtenerConexion

class ControlCalidad:
    def __init__(self, id, lote_id, fecha_control, inspector,
                 estado_control, observaciones=''):
        self.id             = id
        self.lote_id        = lote_id
        self.fecha_control  = fecha_control
        self.inspector      = inspector
        self.estado_control = estado_control
        self.observaciones  = observaciones


class ResultadoParametro:
    def __init__(self, control_id, parametro_id, valor_obtenido, conforme, observacion=''):
        self.control_id     = control_id
        self.parametro_id   = parametro_id
        self.valor_obtenido = valor_obtenido
        self.conforme       = conforme
        self.observacion    = observacion


def listarControles():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT cc.id, l.codigo_lote, p.nombre AS producto,
                       cc.fecha_control, cc.inspector, cc.estado_control,
                       COUNT(rp.id) AS n_parametros,
                       SUM(CASE WHEN rp.conforme=0 THEN 1 ELSE 0 END) AS n_nc
                FROM controles_calidad cc
                JOIN lotes l ON cc.lote_id = l.id
                JOIN productos p ON l.producto_id = p.id
                LEFT JOIN resultados_parametros rp ON rp.control_id = cc.id
                GROUP BY cc.id ORDER BY cc.fecha_control DESC
            """)
            return cur.fetchall()
    finally:
        conn.close()


def obtenerControlxID(control_id):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT cc.*, l.codigo_lote, p.nombre AS producto
                FROM controles_calidad cc
                JOIN lotes l ON cc.lote_id = l.id
                JOIN productos p ON l.producto_id = p.id
                WHERE cc.id = %s
            """, (control_id,))
            return cur.fetchone()
    finally:
        conn.close()


def obtenerResultadosxControl(control_id):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT rp.*, pq.nombre AS parametro, pq.unidad,
                       pq.valor_min, pq.valor_max, pq.critico, pq.categoria
                FROM resultados_parametros rp
                JOIN parametros_calidad pq ON rp.parametro_id = pq.id
                WHERE rp.control_id = %s ORDER BY pq.critico DESC, pq.categoria
            """, (control_id,))
            return cur.fetchall()
    finally:
        conn.close()


def insertarControl(obj: ControlCalidad, resultados: list):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO controles_calidad
                    (lote_id, fecha_control, inspector, estado_control, observaciones)
                VALUES (%s, %s, %s, %s, %s)
            """, (obj.lote_id, obj.fecha_control, obj.inspector,
                  obj.estado_control, obj.observaciones))
            control_id = cur.lastrowid

            for r in resultados:
                cur.execute("""
                    INSERT INTO resultados_parametros
                        (control_id, parametro_id, valor_obtenido, conforme, observacion)
                    VALUES (%s, %s, %s, %s, %s)
                """, (control_id, r.parametro_id, r.valor_obtenido,
                      r.conforme, r.observacion))

            if obj.estado_control == 'no_conforme':
                cur.execute("UPDATE lotes SET estado='no_conforme' WHERE id=%s",
                            (obj.lote_id,))
            else:
                cur.execute("""
                    UPDATE lotes SET estado='conforme'
                    WHERE id=%s AND estado NOT IN ('no_conforme','liberado')
                """, (obj.lote_id,))

        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def listarParametros():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, nombre, unidad, valor_min, valor_max, critico, categoria
                FROM parametros_calidad WHERE activo=1
                ORDER BY critico DESC, categoria, nombre
            """)
            return cur.fetchall()
    finally:
        conn.close()


def listarLotesActivos():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT l.id, l.codigo_lote, p.nombre AS producto
                FROM lotes l JOIN productos p ON l.producto_id = p.id
                WHERE l.estado NOT IN ('liberado')
                ORDER BY l.fecha_produccion DESC
            """)
            return cur.fetchall()
    finally:
        conn.close()
