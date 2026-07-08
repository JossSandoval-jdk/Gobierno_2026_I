from bd import obtenerConexion

class Proceso:
    def __init__(self, id, producto_id, nombre, descripcion='', activo=1):
        self.id           = id
        self.producto_id  = producto_id
        self.nombre       = nombre
        self.descripcion  = descripcion
        self.activo       = activo


def listarProcesos(activo=None):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            query = """
                SELECT p.*, pr.nombre AS producto
                FROM procesos p
                JOIN productos pr ON pr.id = p.producto_id
                WHERE 1=1
            """
            params = []
            if activo is not None:
                query += " AND p.activo = %s"
                params.append(activo)
            query += " ORDER BY p.nombre"
            cur.execute(query, params)
            return cur.fetchall()
    finally:
        conn.close()


def obtenerProcesoxID(proceso_id):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT p.*, pr.nombre AS producto
                FROM procesos p
                JOIN productos pr ON pr.id = p.producto_id
                WHERE p.id = %s
            """, (proceso_id,))
            return cur.fetchone()
    finally:
        conn.close()


def insertarProceso(obj: Proceso, maquinas_ids=None):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO procesos (producto_id, nombre, descripcion, activo)
                VALUES (%s, %s, %s, %s)
            """, (obj.producto_id, obj.nombre, obj.descripcion, obj.activo))
            proceso_id = cur.lastrowid
            if maquinas_ids:
                for mid in maquinas_ids:
                    cur.execute("""
                        INSERT INTO proceso_maquinas (proceso_id, maquina_id)
                        VALUES (%s, %s)
                    """, (proceso_id, mid))
        conn.commit()
        return proceso_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def actualizarProceso(obj: Proceso, maquinas_ids=None):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE procesos
                SET producto_id=%s, nombre=%s, descripcion=%s, activo=%s
                WHERE id=%s
            """, (obj.producto_id, obj.nombre, obj.descripcion, obj.activo, obj.id))
            if maquinas_ids is not None:
                cur.execute("DELETE FROM proceso_maquinas WHERE proceso_id = %s", (obj.id,))
                for mid in maquinas_ids:
                    cur.execute("""
                        INSERT INTO proceso_maquinas (proceso_id, maquina_id)
                        VALUES (%s, %s)
                    """, (obj.id, mid))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def obtenerMaquinasxProceso(proceso_id):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT m.*
                FROM proceso_maquinas pm
                JOIN maquinas m ON m.id = pm.maquina_id
                WHERE pm.proceso_id = %s
                ORDER BY m.nombre
            """, (proceso_id,))
            return cur.fetchall()
    finally:
        conn.close()
