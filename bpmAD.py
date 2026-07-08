from bd import obtenerConexion

class AuditoriaBPM:
    def __init__(self, id, codigo, responsable, telefono, email,
                 motivo, fecha_auditoria, auditor, observaciones=''):
        self.id              = id
        self.codigo          = codigo
        self.responsable     = responsable
        self.telefono        = telefono
        self.email           = email
        self.motivo          = motivo
        self.fecha_auditoria = fecha_auditoria
        self.auditor         = auditor
        self.observaciones   = observaciones


def listarAuditorias():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, codigo, responsable, fecha_auditoria, auditor,
                       motivo, estado, porcentaje, calificativo, creado_en,
                       puntaje_obtenido, puntaje_total_pt, puntaje_no_aplica
                FROM bpm_auditorias ORDER BY fecha_auditoria DESC
            """)
            return cur.fetchall()
    finally:
        conn.close()


def obtenerAuditoriaxID(auditoria_id):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM bpm_auditorias WHERE id=%s", (auditoria_id,))
            return cur.fetchone()
    finally:
        conn.close()


def insertarAuditoria(obj: AuditoriaBPM):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO bpm_auditorias
                    (codigo, responsable, telefono, email, motivo,
                     fecha_auditoria, auditor, observaciones)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
            """, (obj.codigo, obj.responsable, obj.telefono, obj.email,
                  obj.motivo, obj.fecha_auditoria, obj.auditor, obj.observaciones))
            new_id = cur.lastrowid
        conn.commit()
        return new_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def contarAuditorias():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*)+1 AS n FROM bpm_auditorias")
            return cur.fetchone()['n']
    finally:
        conn.close()


def obtenerRequisitosConRespuestas(auditoria_id):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT s.codigo, s.nombre AS seccion,
                       r.id AS req_id, r.numero, r.descripcion, r.puntaje,
                       COALESCE(br.resultado, 'cumple') AS resultado,
                       COALESCE(br.observacion, '')     AS observacion
                FROM bpm_secciones s
                JOIN bpm_requisitos r ON r.seccion_id = s.id
                LEFT JOIN bpm_respuestas br
                       ON br.auditoria_id = %s AND br.requisito_id = r.id
                ORDER BY s.orden, r.numero
            """, (auditoria_id,))
            return cur.fetchall()
    finally:
        conn.close()


def guardarRespuestas(auditoria_id, respuestas, finalizar=False):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            for r in respuestas:
                cur.execute("""
                    INSERT INTO bpm_respuestas
                        (auditoria_id, requisito_id, resultado, observacion)
                    VALUES (%s,%s,%s,%s)
                    ON DUPLICATE KEY UPDATE resultado=%s, observacion=%s
                """, (auditoria_id, r['requisito_id'], r['resultado'], r['observacion'],
                      r['resultado'], r['observacion']))

            cur.execute("""
                SELECT
                    SUM(CASE WHEN br.resultado='cumple'    THEN req.puntaje ELSE 0 END) AS pto,
                    SUM(CASE WHEN br.resultado='no_aplica' THEN req.puntaje ELSE 0 END) AS pna
                FROM bpm_respuestas br
                JOIN bpm_requisitos req ON br.requisito_id = req.id
                WHERE br.auditoria_id = %s
            """, (auditoria_id,))
            calc = cur.fetchone()
            pto  = int(calc['pto'] or 0)
            pna  = int(calc['pna'] or 0)
            den  = 60 - pna
            pct  = round(pto * 100 / den, 2) if den > 0 else 0

            if   pct >= 95: calif = 'EXCELENTE'
            elif pct >= 80: calif = 'MUY BUENO'
            elif pct >= 60: calif = 'BUENO'
            elif pct >= 40: calif = 'REGULAR'
            else:           calif = 'DEFICIENTE'

            estado = 'finalizada' if finalizar else 'borrador'
            cur.execute("""
                UPDATE bpm_auditorias
                SET puntaje_obtenido=%s, puntaje_no_aplica=%s,
                    porcentaje=%s, calificativo=%s, estado=%s
                WHERE id=%s
            """, (pto, pna, pct, calif, estado, auditoria_id))

        conn.commit()
        return {'pto': pto, 'pna': pna, 'pct': pct, 'calificativo': calif}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def obtenerResultadoAuditoria(auditoria_id):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT s.codigo, s.nombre,
                       SUM(CASE WHEN br.resultado='cumple'    THEN r.puntaje ELSE 0 END) AS pts_ok,
                       SUM(CASE WHEN br.resultado='no_aplica' THEN r.puntaje ELSE 0 END) AS pts_na,
                       SUM(r.puntaje) AS pts_max,
                       SUM(CASE WHEN br.resultado='cumple'    THEN 1 ELSE 0 END) AS n_cumple,
                       SUM(CASE WHEN br.resultado='no_cumple' THEN 1 ELSE 0 END) AS n_nc,
                       SUM(CASE WHEN br.resultado='no_aplica' THEN 1 ELSE 0 END) AS n_na
                FROM bpm_secciones s
                JOIN bpm_requisitos r ON r.seccion_id = s.id
                LEFT JOIN bpm_respuestas br
                       ON br.auditoria_id=%s AND br.requisito_id=r.id
                GROUP BY s.id, s.codigo, s.nombre ORDER BY s.orden
            """, (auditoria_id,))
            secciones = cur.fetchall()

            cur.execute("""
                SELECT r.numero, r.descripcion, r.puntaje,
                       s.nombre AS seccion, br.observacion
                FROM bpm_respuestas br
                JOIN bpm_requisitos r ON br.requisito_id = r.id
                JOIN bpm_secciones s ON r.seccion_id = s.id
                WHERE br.auditoria_id=%s AND br.resultado='no_cumple'
                ORDER BY r.numero
            """, (auditoria_id,))
            no_conformes = cur.fetchall()

        return secciones, no_conformes
    finally:
        conn.close()


def estadisticasBPM():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*) AS total,
                       SUM(CASE WHEN estado='finalizada' THEN 1 ELSE 0 END) AS finalizadas,
                       AVG(CASE WHEN estado='finalizada' THEN porcentaje ELSE NULL END) AS prom_pct,
                       SUM(CASE WHEN calificativo='EXCELENTE' THEN 1 ELSE 0 END) AS excelentes
                FROM bpm_auditorias
            """)
            return cur.fetchone()
    finally:
        conn.close()


def historialBPM():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT codigo, fecha_auditoria, porcentaje, calificativo
                FROM bpm_auditorias WHERE estado='finalizada'
                ORDER BY fecha_auditoria ASC LIMIT 10
            """)
            return cur.fetchall()
    finally:
        conn.close()
