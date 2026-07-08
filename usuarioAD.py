from bd import obtenerConexion
from werkzeug.security import generate_password_hash, check_password_hash


class Usuario:
    def __init__(self, id, nombre_completo, usuario, rol, activo=1):
        self.id              = id
        self.nombre_completo = nombre_completo
        self.usuario         = usuario
        self.rol             = rol
        self.activo          = activo


def obtenerUsuarioPorLogin(usuario):
    """Devuelve el registro completo (incluye password_hash) para validar el login."""
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, nombre_completo, usuario, password_hash, rol, activo
                FROM usuarios WHERE usuario = %s
            """, (usuario,))
            return cur.fetchone()
    finally:
        conn.close()


def validarCredenciales(usuario, password):
    """Retorna el usuario (sin password_hash) si las credenciales son correctas y está activo."""
    row = obtenerUsuarioPorLogin(usuario)
    if not row or not row['activo']:
        return None
    if not check_password_hash(row['password_hash'], password):
        return None
    return {
        'id': row['id'],
        'nombre_completo': row['nombre_completo'],
        'usuario': row['usuario'],
        'rol': row['rol']
    }


def listarUsuarios():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, nombre_completo, usuario, rol, activo, creado_en
                FROM usuarios ORDER BY creado_en DESC
            """)
            return cur.fetchall()
    finally:
        conn.close()


def obtenerUsuarioxID(usuario_id):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, nombre_completo, usuario, rol, activo
                FROM usuarios WHERE id = %s
            """, (usuario_id,))
            return cur.fetchone()
    finally:
        conn.close()


def insertarUsuario(nombre_completo, usuario, password, rol):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO usuarios (nombre_completo, usuario, password_hash, rol)
                VALUES (%s, %s, %s, %s)
            """, (nombre_completo, usuario,
                  generate_password_hash(password, method='pbkdf2:sha256'), rol))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def actualizarEstadoUsuario(usuario_id, activo):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("UPDATE usuarios SET activo=%s WHERE id=%s", (activo, usuario_id))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def verificarPassword(usuario_id, password_actual):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT password_hash FROM usuarios WHERE id = %s", (usuario_id,))
            row = cur.fetchone()
            if not row:
                return False
            return check_password_hash(row['password_hash'], password_actual)
    finally:
        conn.close()


def actualizarUsuario(usuario_id, nombre_completo, usuario, rol, activo):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE usuarios
                SET nombre_completo=%s, usuario=%s, rol=%s, activo=%s
                WHERE id=%s
            """, (nombre_completo, usuario, rol, activo, usuario_id))
        conn.commit()
        return True
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def cambiarPasswordUsuario(usuario_id, password_nueva):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("UPDATE usuarios SET password_hash=%s WHERE id=%s",
                        (generate_password_hash(password_nueva, method='pbkdf2:sha256'), usuario_id))
        conn.commit()
        return True
    except:
        conn.rollback()
        raise
    finally:
        conn.close()
