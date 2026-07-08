from datetime import datetime, timedelta, time
from bd import obtenerConexion


def calcular_turno_actual(ahora=None):
    ahora = ahora or datetime.now()
    hora = ahora.time()
    inicio_dia = time(7, 0)
    inicio_noche = time(19, 0)
    if inicio_dia <= hora < inicio_noche:
        return 'dia', ahora.date()
    if hora >= inicio_noche:
        return 'noche', ahora.date()
    return 'noche', (ahora - timedelta(days=1)).date()


def listarEjecuciones(estado=None):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            query = """
                SELECT e.*, l.codigo_lote, p.nombre AS proceso_nombre,
                       m.nombre AS maquina_nombre
                FROM ejecuciones_proceso e
                JOIN lotes l ON l.id = e.lote_id
                JOIN procesos p ON p.id = e.proceso_id
                JOIN maquinas m ON m.id = e.maquina_id
                WHERE 1=1
            """
            params = []
            if estado:
                query += " AND e.estado = %s"
                params.append(estado)
            query += " ORDER BY e.creado_en DESC"
            cur.execute(query, params)
            return cur.fetchall()
    finally:
        conn.close()


def obtenerEjecucionxID(ejecucion_id):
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
                WHERE e.id = %s
            """, (ejecucion_id,))
            return cur.fetchone()
    finally:
        conn.close()


def insertarEjecucion(lote_id, proceso_id, maquina_id, responsable):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            if not maquina_id:
                cur.execute("""
                    SELECT maquina_id FROM proceso_maquinas WHERE proceso_id = %s LIMIT 1
                """, (proceso_id,))
                row = cur.fetchone()
                if not row:
                    return {"error": "El proceso no tiene máquinas asignadas", "status": 400}
                maquina_id = row['maquina_id']
            else:
                cur.execute("""
                    SELECT 1 FROM proceso_maquinas WHERE proceso_id = %s AND maquina_id = %s
                """, (proceso_id, maquina_id))
                if not cur.fetchone():
                    return {"error": "La máquina no pertenece al proceso seleccionado", "status": 400}

            cur.execute("""
                SELECT id FROM ejecuciones_proceso
                WHERE estado IN ('pendiente_verificacion_maquina', 'en_proceso', 'pendiente_muestras_finales', 'empacando')
                FOR UPDATE
            """)
            if cur.fetchone():
                return {"error": "Ya hay un proceso activo. Debe finalizar o cancelarse antes de iniciar otro.", "status": 409}

            turno, fecha_turno = calcular_turno_actual()

            cur.execute("""
                SELECT vm.id, ep.proceso_id
                FROM verificaciones_maquina vm
                JOIN ejecuciones_proceso ep ON ep.id = vm.ejecucion_id
                WHERE ep.maquina_id = %s AND vm.turno = %s AND vm.fecha_turno = %s
                  AND vm.resultado = 'aprobada'
                ORDER BY vm.fecha_verificacion DESC LIMIT 1
            """, (maquina_id, turno, fecha_turno))
            ultima_vm = cur.fetchone()

            if ultima_vm and ultima_vm['proceso_id'] == proceso_id:
                estado = 'en_proceso'
                verificacion_id = ultima_vm['id']
                fecha_inicio = datetime.now()
            else:
                estado = 'pendiente_verificacion_maquina'
                verificacion_id = None
                fecha_inicio = None

            cur.execute("""
                INSERT INTO ejecuciones_proceso
                    (lote_id, proceso_id, maquina_id, responsable_produccion,
                     turno, fecha_turno, verificacion_id, fecha_inicio, estado)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (lote_id, proceso_id, maquina_id, responsable,
                  turno, fecha_turno, verificacion_id, fecha_inicio, estado))
            ejecucion_id = cur.lastrowid

            if estado == 'pendiente_verificacion_maquina':
                cur.execute("""
                    INSERT INTO alertas (tipo, referencia_tabla, referencia_id, mensaje, nivel, estado, rol_destino)
                    VALUES ('verificacion_pendiente', 'ejecuciones_proceso', %s,
                            'El supervisor solicita verificación de máquina para iniciar el proceso', 'critico', 'nueva', 'inspector')
                """, (ejecucion_id,))

        conn.commit()
        return {"id": ejecucion_id, "estado": estado, "turno": turno, "fecha_turno": str(fecha_turno)}
    except Exception as e:
        conn.rollback()
        raise
    finally:
        conn.close()


def verificarMaquina(ejecucion_id, inspector, resultado, observaciones=''):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            ej = obtenerEjecucionxID(ejecucion_id)
            if not ej:
                return {"error": "Ejecución no encontrada", "status": 404}

            turno, fecha_turno = calcular_turno_actual()

            cur.execute("""
                INSERT INTO verificaciones_maquina
                    (ejecucion_id, maquina_id, inspector, turno, fecha_turno,
                     fecha_verificacion, resultado, observaciones)
                VALUES (%s, %s, %s, %s, %s, NOW(), %s, %s)
            """, (ejecucion_id, ej['maquina_id'], inspector, turno, fecha_turno, resultado, observaciones))
            verificacion_id = cur.lastrowid

            if resultado == 'aprobada':
                cur.execute("""
                    UPDATE ejecuciones_proceso
                    SET estado = 'en_proceso', fecha_inicio = NOW(), verificacion_id = %s
                    WHERE id = %s
                """, (verificacion_id, ejecucion_id))
            elif resultado == 'rechazada':
                cur.execute("""
                    UPDATE ejecuciones_proceso SET estado = 'maquina_rechazada' WHERE id = %s
                """, (ejecucion_id,))
                cur.execute("""
                    INSERT INTO alertas (tipo, referencia_tabla, referencia_id, mensaje, nivel, estado, rol_destino)
                    VALUES ('maquina_rechazada', 'verificaciones_maquina', %s,
                            'La máquina NO fue aprobada por Calidad. El proceso no puede iniciar.', 'critico', 'nueva', 'supervisor_produccion')
                """, (verificacion_id,))

        conn.commit()
        return {"status": "ok", "verificacion_id": verificacion_id}
    except Exception as e:
        conn.rollback()
        raise
    finally:
        conn.close()


def iniciarEmpaque(ejecucion_id):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE ejecuciones_proceso SET estado = 'empacando'
                WHERE id = %s AND estado IN ('en_proceso', 'pendiente_muestras_finales')
            """, (ejecucion_id,))
            if cur.rowcount == 0:
                return {"error": "La ejecución debe estar en estado 'en_proceso' o 'pendiente_muestras_finales'", "status": 409}
        conn.commit()
        return {"status": "ok"}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def solicitarVerificacion(ejecucion_id, responsable):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT estado FROM ejecuciones_proceso WHERE id = %s", (ejecucion_id,))
            ej = cur.fetchone()
            if not ej:
                return {"error": "Ejecución no encontrada", "status": 404}
            if ej['estado'] not in ('maquina_rechazada', 'pendiente_verificacion_maquina'):
                return {"error": "La ejecución no está en estado de verificación pendiente", "status": 409}

            cur.execute("""
                UPDATE ejecuciones_proceso SET estado = 'pendiente_verificacion_maquina' WHERE id = %s
            """, (ejecucion_id,))

            cur.execute("""
                INSERT INTO alertas (tipo, referencia_tabla, referencia_id, mensaje, nivel, estado, rol_destino)
                VALUES ('verificacion_pendiente', 'ejecuciones_proceso', %s,
                        'El supervisor solicita verificación de máquina para iniciar el proceso', 'critico', 'nueva', 'inspector')
            """, (ejecucion_id,))
        conn.commit()
        return {"status": "ok"}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def solicitarMuestrasFinales(ejecucion_id, solicitado_por):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, estado FROM ejecuciones_proceso WHERE id = %s", (ejecucion_id,))
            ej = cur.fetchone()
            if not ej:
                return {"error": "Ejecución no encontrada", "status": 404}
            if ej['estado'] not in ('en_proceso', 'empacando'):
                return {"error": "La ejecución debe estar en estado 'en_proceso' o 'empacando'", "status": 409}

            cur.execute("""
                UPDATE ejecuciones_proceso SET estado = 'pendiente_muestras_finales' WHERE id = %s
            """, (ejecucion_id,))
            cur.execute("""
                INSERT INTO alertas (tipo, referencia_tabla, referencia_id, mensaje, nivel, estado, rol_destino)
                VALUES ('muestras_finales', 'ejecuciones_proceso', %s,
                        'El supervisor solicita muestras finales. Acérquese a la línea para tomar la muestra.',
                        'advertencia', 'nueva', 'inspector')
            """, (ejecucion_id,))
            cur.execute("""
                INSERT INTO alertas (tipo, referencia_tabla, referencia_id, mensaje, nivel, estado, rol_destino)
                VALUES ('muestras_finales', 'ejecuciones_proceso', %s,
                        'El supervisor solicita muestras finales. Acérquese a la línea para tomar la muestra.',
                        'advertencia', 'nueva', 'asistente_calidad')
            """, (ejecucion_id,))
        conn.commit()
        return {"status": "ok"}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def cancelarEjecucion(ejecucion_id, incidencia_id, cancelado_por):
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, estado FROM ejecuciones_proceso WHERE id = %s", (ejecucion_id,))
            ej = cur.fetchone()
            if not ej:
                return {"error": "Ejecución no encontrada", "status": 404}
            if ej['estado'] in ('cancelado', 'finalizado'):
                return {"error": f"No se puede cancelar una ejecución en estado '{ej['estado']}'", "status": 409}

            cur.execute("""
                UPDATE ejecuciones_proceso
                SET estado = 'cancelado', incidencia_cancelacion_id = %s, fecha_fin = NOW()
                WHERE id = %s
            """, (incidencia_id, ejecucion_id))
        conn.commit()
        return {"status": "ok"}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def listarLotesDisponibles():
    conn = obtenerConexion()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT l.id, l.codigo_lote, p.nombre AS producto
                FROM lotes l
                JOIN productos p ON p.id = l.producto_id
                WHERE l.estado NOT IN ('liberado', 'no_conforme')
                  AND l.id NOT IN (SELECT lote_id FROM ejecuciones_proceso WHERE estado IN ('pendiente_verificacion_maquina', 'en_proceso', 'pendiente_muestras_finales', 'empacando'))
                ORDER BY l.fecha_produccion DESC
            """)
            return cur.fetchall()
    finally:
        conn.close()
