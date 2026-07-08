from bd import obtenerConexion

class Maquina:
    def __init__(self, id, codigo, nombre, tipo='', ubicacion='',
                 estado='operativa'):
        self.id        = id
        self.codigo    = codigo
        self.nombre    = nombre
        self.tipo      = tipo
        self.ubicacion = ubicacion
        self.estado    = estado


def listarMaquinas(estado=None):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            query = "SELECT * FROM maquinas WHERE 1=1"
            params = []
            if estado:
                query += " AND estado = %s"
                params.append(estado)
            query += " ORDER BY nombre"
            cur.execute(query, params)
            return cur.fetchall()
    finally:
        conn.close()


def obtenerMaquinaxID(maquina_id):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM maquinas WHERE id = %s", (maquina_id,))
            return cur.fetchone()
    finally:
        conn.close()


def insertarMaquina(obj: Maquina):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO maquinas (codigo, nombre, tipo, ubicacion, estado)
                VALUES (%s, %s, %s, %s, %s)
            """, (obj.codigo, obj.nombre, obj.tipo, obj.ubicacion, obj.estado))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def actualizarMaquina(obj: Maquina):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE maquinas
                SET codigo=%s, nombre=%s, tipo=%s, ubicacion=%s, estado=%s
                WHERE id=%s
            """, (obj.codigo, obj.nombre, obj.tipo, obj.ubicacion, obj.estado, obj.id))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
