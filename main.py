from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, abort, session
from datetime import datetime, date

import os
import logging

import bd
from loteAD      import (Lote, listarLotes, obtenerLotexID, insertarLote,
                          actualizarEstadoLote, contarLotes, listarProductos,
                           listarControlesxLote, listarIncidenciasxLote,
                           trazabilidadEventos, trazabilidadEventosTodos)
from controlAD   import (ControlCalidad, ResultadoParametro, listarControles,
                          obtenerControlxID, obtenerResultadosxControl,
                          insertarControl, listarParametros, listarLotesActivos)
from incidenciaAD import (Incidencia, listarIncidencias, insertarIncidencia,
                           cerrarIncidencia, listarLotesTodos, listarParametrosTodos)
from bpmAD       import (AuditoriaBPM, listarAuditorias, obtenerAuditoriaxID,
                          insertarAuditoria, contarAuditorias,
                          obtenerRequisitosConRespuestas, guardarRespuestas,
                          obtenerResultadoAuditoria, estadisticasBPM, historialBPM)
from dashboardAD import (obtenerKPIsGenerales, obtenerKPIControles,
                          obtenerIncidenciasAbiertas, obtenerUltimosLotes,
                          obtenerTendenciaMensual, obtenerDistribucionEstados,
                          obtenerParametrosNC, obtenerTrazabilidad,
                          obtenerStatsTrazabilidad)
from usuarioAD  import (listarUsuarios, insertarUsuario, actualizarUsuario,
                         actualizarEstadoUsuario,
                         cambiarPasswordUsuario, verificarPassword, obtenerUsuarioxID)
from auth       import (login_required, rol_requerido, iniciarSesion, cerrarSesion)
from maquinaAD  import (Maquina, listarMaquinas, obtenerMaquinaxID,
                         insertarMaquina, actualizarMaquina)
from procesoAD  import (Proceso, listarProcesos, obtenerProcesoxID,
                         insertarProceso, actualizarProceso, obtenerMaquinasxProceso)
from ejecucionAD import (listarEjecuciones, obtenerEjecucionxID,
                           insertarEjecucion, verificarMaquina,
                           iniciarEmpaque, cancelarEjecucion,
                           solicitarVerificacion, solicitarMuestrasFinales,
                           listarLotesDisponibles, calcular_turno_actual)
from muestraAD  import (listarMuestras, obtenerMuestraxID, insertarMuestra,
                         registrarParametroMuestra, obtenerParametrosxMuestra,
                         actualizarMuestra, marcarEnvioLaboratorio)
from laboratorioAD import (listarLaboratorios, listarMuestrasPendientesLab,
                            cerrarResultadoLaboratorio, subirDocumentoMuestra,
                            listarDocumentosxMuestra)
from informeAD  import (generarInforme, obtenerInformes)
from alertaAD   import (listarAlertas, obtenerAlerta, actualizarEstadoAlerta)
from gerenciaAD import (escalarIncidencia, decidirIncidencia, panelGerencia)

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'agrolac_mea01_2026')
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024

UPLOAD_FOLDER = 'static/uploads/muestras'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


# ════════════════════════════════════════════════════════════════════════════
#  AUTENTICACIÓN
# ════════════════════════════════════════════════════════════════════════════
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        usuario  = request.form.get('usuario', '').strip()
        password = request.form.get('password', '')
        if iniciarSesion(usuario, password):
            destino = request.args.get('next') or url_for('dashboard')
            return redirect(destino)
        flash('Usuario o contraseña incorrectos.', 'danger')
        return render_template('login.html', usuario_previo=usuario)
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    cerrarSesion()
    flash('Sesión cerrada correctamente.', 'success')
    return redirect(url_for('login'))


# ── Errores ───────────────────────────────────────────────────────────────────
@app.errorhandler(400)
def error_400(e):
    return render_template('error400.html'), 400

@app.errorhandler(500)
def error_500(e):
    return render_template('error500.html'), 500


# ════════════════════════════════════════════════════════════════════════════
#  DASHBOARD
# ════════════════════════════════════════════════════════════════════════════
@app.route('/')
@login_required
def dashboard():
    try:
        kpis = obtenerKPIsGenerales()
        kpis['pct_conformidad'] = (
            round(kpis['lotes_conformes'] * 100 / kpis['total_lotes'], 1)
            if kpis['total_lotes'] > 0 else 0
        )
        ctrl_kpi = obtenerKPIControles()
        ctrl_kpi['pct'] = (
            round(ctrl_kpi['conformes'] * 100 / ctrl_kpi['total'], 1)
            if ctrl_kpi['total'] > 0 else 0
        )
        return render_template('dashboard.html',
            kpis=kpis,
            controles_kpi=ctrl_kpi,
            incidencias_abiertas=obtenerIncidenciasAbiertas(),
            ultimos_lotes=obtenerUltimosLotes()
        )
    except Exception as e:
        abort(500)


# ════════════════════════════════════════════════════════════════════════════
#  LOTES
# ════════════════════════════════════════════════════════════════════════════
@app.route('/lotes')
@login_required
def lotes():
    try:
        estado   = request.args.get('estado', '')
        producto = request.args.get('producto', '')
        return render_template('lotes.html',
            lotes=listarLotes(estado, producto),
            productos=listarProductos(),
            estado_filtro=estado,
            producto_filtro=producto
        )
    except Exception as e:
        logging.error(f"Error en dashboard: {e}")
        abort(500)


@app.route('/lotes/nuevo', methods=['GET', 'POST'])
@login_required
def nuevo_lote():
    if request.method == 'POST':
        if session.get('user_rol') not in ('supervisor_produccion', 'inspector', 'administrador'):
            flash('No autorizado.', 'danger')
            return redirect(url_for('lotes'))
        try:
            n      = contarLotes()
            codigo = request.form.get('codigo_lote', '').strip().upper()
            if not codigo:
                codigo = f"LOT-{datetime.now().year}-{n:03d}"
            obj = Lote(0, codigo,
                       request.form['producto_id'],
                       request.form['fecha_produccion'],
                       request.form['cantidad_kg'],
                       observaciones=request.form.get('observaciones', ''))
            if insertarLote(obj):
                flash(f'Lote {codigo} registrado correctamente.', 'success')
                return redirect(url_for('lotes'))
        except Exception as e:
            logging.error(f"Error en nuevo_lote: {e}")
            flash('Error al registrar el lote.', 'danger')

    n = contarLotes()
    return render_template('nuevo_lote.html',
        productos=listarProductos(),
        codigo_sugerido=f"LOT-{datetime.now().year}-{n:03d}",
        hoy=date.today().isoformat()
    )


@app.route('/lotes/<int:lote_id>')
@login_required
def detalle_lote(lote_id):
    try:
        lote = obtenerLotexID(lote_id)
        if not lote:
            flash('Lote no encontrado.', 'warning')
            return redirect(url_for('lotes'))
        return render_template('detalle_lote.html',
            lote=lote,
            controles=listarControlesxLote(lote_id),
            incidencias=listarIncidenciasxLote(lote_id),
            today=date.today()
        )
    except Exception as e:
        logging.error(f"Error en detalle_lote: {e}")
        abort(500)


@app.route('/lotes/<int:lote_id>/estado', methods=['POST'])
@login_required
def cambiar_estado_lote(lote_id):
    try:
        if session.get('user_rol') not in ('administrador', 'supervisor_produccion', 'inspector'):
            flash('No tienes permiso para cambiar el estado del lote.', 'danger')
            return redirect(url_for('detalle_lote', lote_id=lote_id))
        if actualizarEstadoLote(lote_id, request.form['estado']):
            flash('Estado actualizado.', 'success')
        else:
            flash('Transición de estado no permitida.', 'danger')
    except Exception as e:
        logging.error(f"Error en cambiar_estado_lote: {e}")
        flash('Error al actualizar estado.', 'danger')
    return redirect(url_for('detalle_lote', lote_id=lote_id))


@app.route('/lotes/<int:lote_id>/trazabilidad-eventos')
@login_required
def api_trazabilidad_eventos(lote_id):
    try:
        return jsonify(trazabilidadEventos(lote_id))
    except Exception:
        return jsonify([])


# ════════════════════════════════════════════════════════════════════════════
#  CONTROLES DE CALIDAD
# ════════════════════════════════════════════════════════════════════════════
@app.route('/controles')
@login_required
def controles():
    try:
        return render_template('controles.html', controles=listarControles())
    except Exception as e:
        logging.error(f"Error en controles: {e}")
        abort(500)


@app.route('/controles/nuevo', methods=['GET', 'POST'])
@login_required
def nuevo_control():
    if request.method == 'POST':
        if session.get('user_rol') not in ('inspector', 'asistente_calidad', 'administrador'):
            flash('No autorizado.', 'danger')
            return redirect(url_for('controles'))
        try:
            param_ids = request.form.getlist('parametro_id[]')
            valores   = request.form.getlist('valor[]')
            conformes = request.form.getlist('conforme[]')
            obs_p     = request.form.getlist('obs_param[]')

            hay_nc = any(str(pid) not in conformes for pid in param_ids)
            estado_control = 'no_conforme' if hay_nc else 'conforme'

            obj = ControlCalidad(0,
                request.form['lote_id'],
                request.form['fecha_control'],
                request.form['inspector'].strip(),
                estado_control,
                request.form.get('observaciones', '')
            )
            resultados = [
                ResultadoParametro(0, pid,
                    valores[i] if i < len(valores) else '',
                    1 if str(pid) in conformes else 0,
                    obs_p[i] if i < len(obs_p) else '')
                for i, pid in enumerate(param_ids)
            ]
            if insertarControl(obj, resultados):
                flash(f'Control registrado — {estado_control.upper()}.', 'success')
                return redirect(url_for('controles'))
        except Exception as e:
            logging.error(f"Error en nuevo_control: {e}")
            flash('Error al registrar el control.', 'danger')

    return render_template('nuevo_control.html',
        lotes=listarLotesActivos(),
        parametros=listarParametros(),
        ahora=datetime.now().strftime('%Y-%m-%dT%H:%M')
    )


@app.route('/controles/<int:control_id>')
@login_required
def detalle_control(control_id):
    try:
        return render_template('detalle_control.html',
            control=obtenerControlxID(control_id),
            resultados=obtenerResultadosxControl(control_id)
        )
    except Exception:
        abort(500)


# ════════════════════════════════════════════════════════════════════════════
#  INCIDENCIAS
# ════════════════════════════════════════════════════════════════════════════
@app.route('/incidencias')
@login_required
def incidencias():
    try:
        estado = request.args.get('estado', '')
        return render_template('incidencias.html',
            incidencias=listarIncidencias(estado), estado_f=estado)
    except Exception as e:
        logging.error(f"Error en incidencias: {e}")
        abort(500)


@app.route('/incidencias/nueva', methods=['GET', 'POST'])
@login_required
def nueva_incidencia():
    if request.method == 'POST':
        if session.get('user_rol') not in ('supervisor_produccion', 'inspector', 'asistente_calidad', 'administrador'):
            flash('No autorizado.', 'danger')
            return redirect(url_for('incidencias'))
        try:
            obj = Incidencia(0,
                request.form['lote_id'],
                request.form['tipo'],
                request.form['descripcion'].strip(),
                request.form.get('parametro_id') or None,
                request.form['responsable'].strip(),
                request.form.get('fecha_limite') or None
            )
            if insertarIncidencia(obj):
                flash('Incidencia registrada.', 'success')
                return redirect(url_for('incidencias'))
        except Exception as e:
            logging.error(f"Error en nueva_incidencia: {e}")
            flash('Error al registrar la incidencia.', 'danger')

    return render_template('nueva_incidencia.html',
        lotes=listarLotesTodos(),
        parametros=listarParametrosTodos(),
        hoy=date.today().isoformat()
    )


@app.route('/incidencias/<int:inc_id>/cerrar', methods=['POST'])
@login_required
def cerrar_incidencia(inc_id):
    if session.get('user_rol') not in ('inspector', 'supervisor_produccion', 'administrador'):
        flash('No autorizado.', 'danger')
        return redirect(url_for('incidencias'))
    try:
        if cerrarIncidencia(inc_id, request.form['accion_tomada'].strip()):
            flash('Incidencia cerrada.', 'success')
    except Exception as e:
        logging.error(f"Error en cerrar_incidencia: {e}")
        flash('Error al cerrar la incidencia.', 'danger')
    return redirect(url_for('incidencias'))


# ════════════════════════════════════════════════════════════════════════════
#  TRAZABILIDAD
# ════════════════════════════════════════════════════════════════════════════
@app.route('/trazabilidad')
@rol_requerido('administrador')
def trazabilidad():
    try:
        page = request.args.get('page', 1, type=int)
        per_page = 50
        datos, total = obtenerTrazabilidad(page, per_page)
        paginas = range(1, (total // per_page) + (2 if total % per_page else 1))
        stats = obtenerStatsTrazabilidad()
        return render_template('trazabilidad.html',
                               datos=datos, page=page, per_page=per_page,
                               total=total, paginas=paginas, stats=stats)
    except Exception:
        abort(500)


# ════════════════════════════════════════════════════════════════════════════
#  USUARIOS (solo Administrador)
# ════════════════════════════════════════════════════════════════════════════
@app.route('/usuarios')
@rol_requerido('administrador')
def usuarios():
    try:
        return render_template('usuarios/lista.html', usuarios=listarUsuarios())
    except Exception as e:
        logging.error(f"Error en trazabilidad: {e}")
        abort(500)


@app.route('/usuarios/nuevo', methods=['GET', 'POST'])
@rol_requerido('administrador')
def nuevo_usuario():
    if request.method == 'POST':
        try:
            if insertarUsuario(
                request.form['nombre_completo'].strip(),
                request.form['usuario'].strip(),
                request.form['password'],
                request.form['rol']
            ):
                flash('Usuario registrado correctamente.', 'success')
                return redirect(url_for('usuarios'))
        except Exception as e:
            logging.error(f"Error en nuevo_usuario: {e}")
            flash('Error al registrar el usuario (¿usuario ya existe?).', 'danger')

    return render_template('usuarios/nuevo.html')


@app.route('/usuarios/<int:usuario_id>/editar', methods=['GET', 'POST'])
@rol_requerido('administrador')
def editar_usuario(usuario_id):
    user = obtenerUsuarioxID(usuario_id)
    if not user:
        flash('Usuario no encontrado.', 'warning')
        return redirect(url_for('usuarios'))

    if request.method == 'POST':
        try:
            actualizarUsuario(
                usuario_id,
                request.form['nombre_completo'].strip(),
                request.form['usuario'].strip(),
                request.form['rol'],
                request.form.get('activo', 1)
            )
            flash('Usuario actualizado correctamente.', 'success')
            return redirect(url_for('usuarios'))
        except Exception as e:
            logging.error(f"Error en editar_usuario: {e}")
            flash('Error al actualizar el usuario.', 'danger')

    return render_template('usuarios/nuevo.html', usuario=user)


@app.route('/cambiar-password', methods=['GET', 'POST'])
@login_required
def cambiar_password():
    if request.method == 'POST':
        try:
            actual = request.form['password_actual']
            nueva  = request.form['password_nueva']
            conf   = request.form['password_confirmar']
            if not verificarPassword(session['user_id'], actual):
                flash('Contraseña actual incorrecta.', 'danger')
            elif nueva != conf:
                flash('Las contraseñas nuevas no coinciden.', 'danger')
            elif len(nueva) < 6:
                flash('La contraseña debe tener al menos 6 caracteres.', 'danger')
            else:
                cambiarPasswordUsuario(session['user_id'], nueva)
                flash('Contraseña actualizada correctamente.', 'success')
                return redirect(url_for('dashboard'))
        except Exception as e:
            logging.error(f"Error en cambiar_password: {e}")
            flash('Error al cambiar la contraseña.', 'danger')

    return render_template('cambiar_password.html')


@app.route('/usuarios/<int:usuario_id>/estado', methods=['POST'])
@rol_requerido('administrador')
def cambiar_estado_usuario(usuario_id):
    try:
        if actualizarEstadoUsuario(usuario_id, request.form['activo']):
            flash('Estado del usuario actualizado.', 'success')
    except Exception as e:
        logging.error(f"Error en cambiar_estado_usuario: {e}")
        flash('Error al actualizar el usuario.', 'danger')
    return redirect(url_for('usuarios'))


# ════════════════════════════════════════════════════════════════════════════
#  AUDITORÍAS BPM
# ════════════════════════════════════════════════════════════════════════════
@app.route('/bpm')
@login_required
def bpm_lista():
    try:
        return render_template('bpm/lista.html',
            auditorias=listarAuditorias(),
            stats=estadisticasBPM()
        )
    except Exception as e:
        logging.error(f"Error en bpm_lista: {e}")
        abort(500)


@app.route('/bpm/nueva', methods=['GET', 'POST'])
@login_required
def bpm_nueva():
    if request.method == 'POST':
        try:
            n      = contarAuditorias()
            codigo = f"BPM-{datetime.now().year}-{n:03d}"
            obj    = AuditoriaBPM(0, codigo,
                request.form['responsable'].strip(),
                request.form.get('telefono', '').strip(),
                request.form.get('email', '').strip(),
                request.form['motivo'].strip(),
                request.form['fecha_auditoria'],
                request.form['auditor'].strip(),
                request.form.get('observaciones', '').strip()
            )
            new_id = insertarAuditoria(obj)
            flash(f'Auditoría {codigo} creada.', 'success')
            return redirect(url_for('bpm_evaluar', auditoria_id=new_id))
        except Exception as e:
            logging.error(f"Error en bpm_nueva: {e}")
            flash('Error al crear la auditoría.', 'danger')

    return render_template('bpm/nueva.html', hoy=date.today().isoformat())


@app.route('/bpm/<int:auditoria_id>/evaluar', methods=['GET', 'POST'])
@login_required
def bpm_evaluar(auditoria_id):
    auditoria = obtenerAuditoriaxID(auditoria_id)
    if not auditoria:
        flash('Auditoría no encontrada.', 'warning')
        return redirect(url_for('bpm_lista'))

    if request.method == 'POST':
        try:
            req_ids   = request.form.getlist('requisito_id[]')
            resultados= request.form.getlist('resultado[]')
            obs_list  = request.form.getlist('obs_req[]')
            finalizar = request.form.get('accion') == 'finalizar'

            respuestas = [
                {'requisito_id': rid,
                 'resultado':    resultados[i] if i < len(resultados) else 'cumple',
                 'observacion':  obs_list[i]   if i < len(obs_list)   else ''}
                for i, rid in enumerate(req_ids)
            ]
            calc = guardarRespuestas(auditoria_id, respuestas, finalizar)

            if finalizar:
                flash(f"Finalizada — {calc['calificativo']} ({calc['pct']}%)", 'success')
                return redirect(url_for('bpm_resultado', auditoria_id=auditoria_id))
            flash('Avance guardado.', 'success')
            return redirect(url_for('bpm_evaluar', auditoria_id=auditoria_id))
        except Exception:
            flash('Error al guardar.', 'danger')

    items = obtenerRequisitosConRespuestas(auditoria_id)
    secciones = {}
    for item in items:
        sec = item['codigo']
        if sec not in secciones:
            secciones[sec] = {'nombre': item['seccion'], 'requisitos': []}
        secciones[sec]['requisitos'].append(item)

    return render_template('bpm/evaluar.html',
                           auditoria=auditoria, secciones=secciones)


@app.route('/bpm/<int:auditoria_id>/resultado')
@login_required
def bpm_resultado(auditoria_id):
    try:
        auditoria = obtenerAuditoriaxID(auditoria_id)
        secciones, no_conformes = obtenerResultadoAuditoria(auditoria_id)
        return render_template('bpm/resultado.html',
            auditoria=auditoria,
            secciones=secciones,
            no_conformes=no_conformes
        )
    except Exception:
        abort(500)


# ════════════════════════════════════════════════════════════════════════════
#  APIs JSON — gráficos Chart.js
# ════════════════════════════════════════════════════════════════════════════
@app.route('/api/tendencia')
@login_required
def api_tendencia():
    try:
        rows = obtenerTendenciaMensual()
        return jsonify({'labels': [r['mes'] for r in rows],
                        'data':   [float(r['pct_conformidad'] or 0) for r in rows]})
    except Exception as e:
        logging.error(f"Error en api_tendencia: {e}")
        return jsonify({'labels': [], 'data': []})

@app.route('/api/distribucion')
@login_required
def api_distribucion():
    try:
        rows = obtenerDistribucionEstados()
        return jsonify({'labels': [r['estado'].replace('_',' ').title() for r in rows],
                        'data':   [r['cantidad'] for r in rows]})
    except Exception as e:
        logging.error(f"Error en api_distribucion: {e}")
        return jsonify({'labels': [], 'data': []})

@app.route('/api/params_nc')
@login_required
def api_params_nc():
    try:
        rows = obtenerParametrosNC()
        return jsonify({'labels': [r['nombre'] for r in rows],
                        'data':   [r['total_nc'] for r in rows]})
    except Exception as e:
        logging.error(f"Error en api_params_nc: {e}")
        return jsonify({'labels': [], 'data': []})

@app.route('/api/trazabilidad/params')
@login_required
def api_trazabilidad_params():
    try:
        conn = bd.obtenerConexion()
        with conn.cursor() as cur:
            cur.execute("""
                SELECT pq.nombre AS parametro,
                       SUM(CASE WHEN mp.conforme = 1 THEN 1 ELSE 0 END) AS conformes,
                       SUM(CASE WHEN mp.conforme = 0 THEN 1 ELSE 0 END) AS no_conformes
                FROM muestra_parametros mp
                JOIN parametros_calidad pq ON pq.id = mp.parametro_id
                GROUP BY pq.nombre
                ORDER BY pq.nombre
            """)
            params = cur.fetchall()

            cur.execute("""
                SELECT resultado, COUNT(*) AS total
                FROM muestras_calidad
                WHERE resultado != 'pendiente'
                GROUP BY resultado
            """)
            labs = cur.fetchall()

            cur.execute("""
                SELECT conclusion, COUNT(*) AS total
                FROM informes_calidad
                GROUP BY conclusion
            """)
            informes = cur.fetchall()

            resultado = {"parametros": params, "laboratorio": labs, "informes": informes}
        conn.close()
        return jsonify(resultado)
    except Exception as e:
        logging.error(f"Error en api_trazabilidad_params: {e}")
        return jsonify({}), 500


@app.route('/api/trazabilidad/eventos')
@login_required
def api_trazabilidad_eventos_global():
    try:
        return jsonify(trazabilidadEventosTodos())
    except Exception as e:
        logging.error(f"Error en api_trazabilidad_eventos: {e}")
        return jsonify([])


@app.route('/api/bpm/historial')
@login_required
def api_bpm_historial():
    try:
        rows = historialBPM()
        return jsonify({
            'labels': [str(r['fecha_auditoria']) for r in rows],
            'data':   [float(r['porcentaje'] or 0) for r in rows],
            'califis':[r['calificativo'] or '' for r in rows]
        })
    except Exception as e:
        logging.error(f"Error en api_bpm_historial: {e}")
        return jsonify({'labels': [], 'data': [], 'califis': []})


# ════════════════════════════════════════════════════════════════════════════
#  MÓDULO NUEVO: MÁQUINAS
# ════════════════════════════════════════════════════════════════════════════
@app.route('/maquinas')
@login_required
def maquinas():
    try:
        return render_template('maquinas.html', maquinas=listarMaquinas())
    except Exception:
        abort(500)


@app.route('/maquinas/nueva', methods=['GET', 'POST'])
@login_required
def nueva_maquina():
    if request.method == 'POST':
        if session.get('user_rol') not in ('supervisor_produccion', 'administrador'):
            flash('No autorizado.', 'danger')
            return redirect(url_for('maquinas'))
        try:
            obj = Maquina(0, request.form['codigo'].strip().upper(),
                          request.form['nombre'].strip(),
                          request.form.get('tipo', ''),
                          request.form.get('ubicacion', ''),
                          request.form.get('estado', 'operativa'))
            insertarMaquina(obj)
            flash('Máquina registrada.', 'success')
            return redirect(url_for('maquinas'))
        except Exception:
            flash('Error al registrar la máquina.', 'danger')

    return render_template('nueva_maquina.html', maquina=None)


@app.route('/maquinas/<int:maquina_id>/editar', methods=['GET', 'POST'])
@login_required
def editar_maquina(maquina_id):
    maq = obtenerMaquinaxID(maquina_id)
    if not maq:
        flash('Máquina no encontrada.', 'warning')
        return redirect(url_for('maquinas'))

    if request.method == 'POST':
        try:
            obj = Maquina(maquina_id, request.form['codigo'].strip().upper(),
                          request.form['nombre'].strip(),
                          request.form.get('tipo', ''),
                          request.form.get('ubicacion', ''),
                          request.form.get('estado', 'operativa'))
            actualizarMaquina(obj)
            flash('Máquina actualizada.', 'success')
            return redirect(url_for('maquinas'))
        except Exception:
            flash('Error al actualizar.', 'danger')

    return render_template('nueva_maquina.html', maquina=maq)


# ════════════════════════════════════════════════════════════════════════════
#  MÓDULO NUEVO: PROCESOS
# ════════════════════════════════════════════════════════════════════════════
@app.route('/procesos')
@login_required
def procesos():
    try:
        procs = listarProcesos()
        maq_por_proc = {p['id']: obtenerMaquinasxProceso(p['id']) for p in procs}
        return render_template('procesos.html',
                               procesos=procs,
                               maquinas_por_proceso=maq_por_proc)
    except Exception:
        abort(500)


@app.route('/procesos/nuevo', methods=['GET', 'POST'])
@login_required
def nuevo_proceso():
    if request.method == 'POST':
        if session.get('user_rol') not in ('supervisor_produccion', 'administrador'):
            flash('No autorizado.', 'danger')
            return redirect(url_for('procesos'))
        try:
            maquinas_ids = request.form.getlist('maquinas_ids')
            obj = Proceso(0, request.form['producto_id'],
                          request.form['nombre'].strip(),
                          request.form.get('descripcion', ''))
            nuevo_id = insertarProceso(obj, maquinas_ids)
            flash('Proceso registrado.', 'success')
            return redirect(url_for('procesos'))
        except Exception:
            flash('Error al registrar.', 'danger')

    return render_template('nuevo_proceso.html', proceso=None,
                           productos=listarProductos(),
                           maquinas=listarMaquinas(),
                           selected_maquinas=[])


@app.route('/procesos/<int:proceso_id>/editar', methods=['GET', 'POST'])
@login_required
def editar_proceso(proceso_id):
    proc = obtenerProcesoxID(proceso_id)
    if not proc:
        flash('Proceso no encontrado.', 'warning')
        return redirect(url_for('procesos'))

    if request.method == 'POST':
        try:
            maquinas_ids = request.form.getlist('maquinas_ids')
            obj = Proceso(proceso_id, request.form.get('producto_id', proc['producto_id']),
                          request.form['nombre'].strip(),
                          request.form.get('descripcion', ''),
                          int(request.form.get('activo', 1)))
            actualizarProceso(obj, maquinas_ids)
            flash('Proceso actualizado.', 'success')
            return redirect(url_for('procesos'))
        except Exception:
            flash('Error al actualizar.', 'danger')

    selected = [m['id'] for m in obtenerMaquinasxProceso(proceso_id)]
    return render_template('nuevo_proceso.html', proceso=proc,
                           productos=listarProductos(),
                           maquinas=listarMaquinas(),
                           selected_maquinas=selected)


@app.route('/procesos/<int:proceso_id>/maquinas')
@login_required
def api_proceso_maquinas(proceso_id):
    try:
        return jsonify(obtenerMaquinasxProceso(proceso_id))
    except Exception:
        return jsonify([])


# ════════════════════════════════════════════════════════════════════════════
#  MÓDULO NUEVO: EJECUCIONES DE PROCESO
# ════════════════════════════════════════════════════════════════════════════
@app.route('/ejecuciones')
@login_required
def ejecuciones():
    try:
        return render_template('ejecuciones.html', ejecuciones=listarEjecuciones())
    except Exception:
        abort(500)


@app.route('/ejecuciones/nueva', methods=['GET', 'POST'])
@login_required
def nueva_ejecucion():
    if request.method == 'POST':
        try:
            if session.get('user_rol') not in ('supervisor_produccion', 'gerente_general', 'administrador'):
                flash('Debes ser supervisor, gerente o administrador.', 'danger')
                return redirect(url_for('ejecuciones'))

            data = request.form
            resultado = insertarEjecucion(
                data['lote_id'], data['proceso_id'],
                None, data['responsable']
            )
            if isinstance(resultado, dict) and 'error' in resultado:
                flash(resultado['error'], 'danger')
            else:
                if resultado['estado'] == 'pendiente_verificacion_maquina':
                    flash('Ejecución creada. Se requiere verificación de máquina por un inspector.', 'warning')
                else:
                    flash(f'Ejecución creada en estado "{resultado["estado"]}"', 'success')
                return redirect(url_for('ejecuciones'))
        except Exception:
            flash('Error al crear ejecución.', 'danger')

    return render_template('nueva_ejecucion.html',
        lotes=listarLotesDisponibles(),
        procesos=listarProcesos(activo=1))


@app.route('/ejecuciones/<int:ejecucion_id>')
@login_required
def detalle_ejecucion(ejecucion_id):
    try:
        e = obtenerEjecucionxID(ejecucion_id)
        if not e:
            flash('Ejecución no encontrada.', 'warning')
            return redirect(url_for('ejecuciones'))

            muestras = listarMuestras(ejecucion_id=ejecucion_id)

            informe = None
            infs = obtenerInformes(ejecucion_id)
        if infs:
            informe = infs[0]

        return render_template('detalle_ejecucion.html',
                               e=e, muestras=muestras, informe=informe)
    except Exception:
        abort(500)


@app.route('/ejecuciones/api', methods=['POST'])
@login_required
def api_crear_ejecucion():
    if session.get('user_rol') not in ('supervisor_produccion', 'gerente_general', 'administrador'):
        return jsonify({"error": "No autorizado"}), 403

    try:
        data = request.get_json()
        if not data:
            return jsonify({"error": "Datos requeridos"}), 400

        maquina_id = data.get('maquina_id')
        if not maquina_id:
            procs = obtenerMaquinasxProceso(data['proceso_id'])
            if procs:
                maquina_id = procs[0]['id']

        resultado = insertarEjecucion(
            data['lote_id'], data['proceso_id'],
            maquina_id, data.get('responsable', session.get('user_nombre', ''))
        )
        if isinstance(resultado, dict) and resultado.get('error'):
            return jsonify(resultado), resultado.get('status', 400)
        return jsonify(resultado), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/ejecuciones/<int:ejecucion_id>/verificar-maquina', methods=['POST'])
@login_required
def verificar_maquina_api(ejecucion_id):
    if session.get('user_rol') not in ('inspector', 'administrador'):
        return jsonify({"error": "No autorizado"}), 403

    try:
        data = request.get_json()
        resultado = verificarMaquina(ejecucion_id, data['inspector'],
                                     data['resultado'], data.get('observaciones', ''))
        if isinstance(resultado, dict) and resultado.get('error'):
            return jsonify(resultado), resultado.get('status', 400)
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/ejecuciones/<int:ejecucion_id>/iniciar-empaque', methods=['POST'])
@login_required
def iniciar_empaque_api(ejecucion_id):
    if session.get('user_rol') not in ('supervisor_produccion', 'gerente_general', 'administrador'):
        flash('No autorizado.', 'danger')
        return redirect(url_for('detalle_ejecucion', ejecucion_id=ejecucion_id))

    try:
        resultado = iniciarEmpaque(ejecucion_id)
        if isinstance(resultado, dict) and resultado.get('error'):
            flash(resultado['error'], 'danger')
        else:
            flash('Empaque iniciado.', 'success')
    except Exception:
        flash('Error al iniciar empaque.', 'danger')
    return redirect(url_for('detalle_ejecucion', ejecucion_id=ejecucion_id))


@app.route('/ejecuciones/<int:ejecucion_id>/solicitar-muestras-finales', methods=['POST'])
@login_required
def solicitar_muestras_finales_api(ejecucion_id):
    if session.get('user_rol') not in ('supervisor_produccion', 'gerente_general', 'administrador'):
        flash('No autorizado.', 'danger')
        return redirect(url_for('detalle_ejecucion', ejecucion_id=ejecucion_id))

    try:
        resultado = solicitarMuestrasFinales(ejecucion_id, session.get('user_nombre', ''))
        if isinstance(resultado, dict) and resultado.get('error'):
            flash(resultado['error'], 'danger')
        else:
            flash('Muestras finales solicitadas. El inspector ha sido notificado.', 'success')
    except Exception:
        flash('Error al solicitar muestras finales.', 'danger')
    return redirect(url_for('detalle_ejecucion', ejecucion_id=ejecucion_id))


@app.route('/ejecuciones/<int:ejecucion_id>/cancelar', methods=['POST'])
@login_required
def cancelar_ejecucion_api(ejecucion_id):
    if session.get('user_rol') not in ('supervisor_produccion', 'gerente_general', 'administrador'):
        return jsonify({"error": "No autorizado"}), 403

    try:
        data = request.get_json()
        resultado = cancelarEjecucion(ejecucion_id, data['incidencia_id'],
                                      data.get('cancelado_por', session.get('user_nombre', '')))
        if isinstance(resultado, dict) and resultado.get('error'):
            return jsonify(resultado), resultado.get('status', 400)
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/ejecuciones/<int:ejecucion_id>/solicitar-verificacion', methods=['POST'])
@login_required
def solicitar_verificacion_api(ejecucion_id):
    if session.get('user_rol') not in ('supervisor_produccion', 'gerente_general', 'administrador'):
        return jsonify({"error": "No autorizado"}), 403

    try:
        resultado = solicitarVerificacion(ejecucion_id, session.get('user_nombre', ''))
        if isinstance(resultado, dict) and resultado.get('error'):
            return jsonify(resultado), resultado.get('status', 400)
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ════════════════════════════════════════════════════════════════════════════
#  MÓDULO NUEVO: MUESTRAS DE PROCESO
# ════════════════════════════════════════════════════════════════════════════
@app.route('/muestras')
@login_required
def muestras():
    try:
        return render_template('muestras.html', muestras=listarMuestras())
    except Exception:
        abort(500)


@app.route('/muestras/nueva', methods=['GET', 'POST'])
@login_required
def nueva_muestra():
    if request.method == 'POST':
        try:
            if session.get('user_rol') not in ('inspector', 'asistente_calidad', 'administrador'):
                flash('No autorizado.', 'danger')
                return redirect(url_for('muestras'))

            res = insertarMuestra(
                request.form['ejecucion_id'],
                request.form['tipo_muestra'],
                request.form['tomada_por'],
                request.form.get('resultado', 'pendiente'),
                request.form.get('observaciones', '')
            )
            if isinstance(res, dict) and res.get('error'):
                flash(res['error'], 'danger')
            else:
                tipomsg = 'Final' if res['tipo_muestra'] == 'final' else 'Durante'
                flash(f'Muestra {tipomsg} registrada como "{res["resultado"]}".', 'success')
                if res['tipo_muestra'] == 'final' and res['resultado'] != 'pendiente':
                    return redirect(url_for('nuevo_informe', ejecucion_id=request.form['ejecucion_id']))
                return redirect(url_for('detalle_muestra', muestra_id=res['id']))
        except Exception:
            flash('Error al registrar muestra.', 'danger')

    ejecucion_id = request.args.get('ejecucion_id', type=int)
    return render_template('nueva_muestra.html',
        ejecuciones=listarEjecuciones(),
        ejecucion_id=ejecucion_id)


@app.route('/muestras/<int:muestra_id>')
@login_required
def detalle_muestra(muestra_id):
    try:
        m = obtenerMuestraxID(muestra_id)
        if not m:
            flash('Muestra no encontrada.', 'warning')
            return redirect(url_for('muestras'))
        return render_template('detalle_muestra.html',
            m=m,
            parametros=listarParametros(),
            parametros_muestra=obtenerParametrosxMuestra(muestra_id),
            documentos=listarDocumentosxMuestra(muestra_id),
            laboratorios=listarLaboratorios()
        )
    except Exception:
        abort(500)


@app.route('/muestras/<int:muestra_id>/parametros', methods=['POST'])
@login_required
def registrar_parametros_api(muestra_id):
    if session.get('user_rol') not in ('inspector', 'asistente_calidad', 'administrador'):
        return jsonify({"error": "No autorizado"}), 403

    try:
        param_ids = request.form.getlist('parametro_id[]')
        valores   = request.form.getlist('valor_obtenido[]')
        conformes = request.form.getlist('conforme[]')

        for i, pid in enumerate(param_ids):
            es_conforme = str(pid) in conformes
            registrarParametroMuestra(
                muestra_id, pid,
                valores[i] if i < len(valores) else '',
                es_conforme, ''
            )
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/muestras/<int:muestra_id>/marcar-laboratorio', methods=['POST'])
@login_required
def marcar_laboratorio_api(muestra_id):
    if session.get('user_rol') not in ('inspector', 'asistente_calidad', 'administrador'):
        return jsonify({"error": "No autorizado"}), 403

    try:
        data = request.get_json() if request.is_json else request.form
        marcarEnvioLaboratorio(muestra_id, data['laboratorio_id'])
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/muestras/<int:muestra_id>', methods=['PATCH'])
@login_required
def actualizar_muestra_api(muestra_id):
    try:
        data = request.get_json()
        res = actualizarMuestra(muestra_id, data['resultado'], data.get('observaciones', ''))
        if isinstance(res, dict) and res.get('error'):
            return jsonify(res), res.get('status', 400)
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/muestras/<int:muestra_id>/documentos', methods=['POST'])
@login_required
def subir_documento_api(muestra_id):
    if session.get('user_rol') not in ('inspector', 'asistente_calidad', 'administrador'):
        return jsonify({"error": "No autorizado"}), 403

    try:
        archivo = request.files.get('archivo')
        if not archivo or archivo.filename == '':
            return jsonify({"error": "Archivo requerido"}), 400

        from werkzeug.utils import secure_filename
        ALLOWED = {'pdf', 'png', 'jpg', 'jpeg', 'doc', 'docx', 'xls', 'xlsx'}
        ext = archivo.filename.rsplit('.', 1)[-1].lower() if '.' in archivo.filename else ''
        if ext not in ALLOWED:
            return jsonify({"error": f"Tipo de archivo .{ext} no permitido"}), 400

        nombre = secure_filename(f"{muestra_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}_{archivo.filename}")
        ruta = os.path.join(UPLOAD_FOLDER, nombre)
        archivo.save(ruta)

        subirDocumentoMuestra(
            muestra_id,
            request.form.get('tipo_documento', 'otro'),
            archivo.filename,
            ruta,
            session.get('user_nombre', '')
        )
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ════════════════════════════════════════════════════════════════════════════
#  MÓDULO NUEVO: LABORATORIO
# ════════════════════════════════════════════════════════════════════════════
@app.route('/laboratorio')
@login_required
def laboratorio():
    try:
        return render_template('laboratorio.html',
                               muestras=listarMuestrasPendientesLab())
    except Exception:
        abort(500)


@app.route('/laboratorios')
@login_required
def api_laboratorios():
    try:
        return jsonify(listarLaboratorios())
    except Exception:
        return jsonify([])


@app.route('/muestras/<int:muestra_id>/cerrar-laboratorio', methods=['PATCH'])
@login_required
def cerrar_laboratorio_api(muestra_id):
    if session.get('user_rol') not in ('inspector', 'asistente_calidad', 'administrador'):
        return jsonify({"error": "No autorizado"}), 403

    try:
        data = request.get_json()
        cerrarResultadoLaboratorio(muestra_id, data['resultado'], data['fecha_resultado_lab'])
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ════════════════════════════════════════════════════════════════════════════
#  MÓDULO NUEVO: INFORMES DE CALIDAD
# ════════════════════════════════════════════════════════════════════════════
@app.route('/informes')
@login_required
def informes():
    try:
        return render_template('informes.html', informes=obtenerInformes())
    except Exception:
        abort(500)


@app.route('/ejecuciones/<int:ejecucion_id>/informe', methods=['GET', 'POST'])
@login_required
def nuevo_informe(ejecucion_id):
    if session.get('user_rol') not in ('inspector', 'administrador'):
        flash('No autorizado.', 'danger')
        return redirect(url_for('detalle_ejecucion', ejecucion_id=ejecucion_id))

    e = obtenerEjecucionxID(ejecucion_id)
    if not e:
        flash('Ejecución no encontrada.', 'warning')
        return redirect(url_for('ejecuciones'))

    if request.method == 'POST':
        try:
            resultado = generarInforme(
                ejecucion_id,
                request.form['elaborado_por'],
                request.form['conclusion'],
                request.form.get('cantidad_merma_kg') or None,
                request.form.get('observaciones', '')
            )
            if isinstance(resultado, dict) and resultado.get('error'):
                flash(resultado['error'], 'danger')
            else:
                flash(f'Informe generado — lote {resultado["estado_lote"]}.', 'success')
                return redirect(url_for('detalle_ejecucion', ejecucion_id=ejecucion_id))
        except Exception:
            flash('Error al generar informe.', 'danger')

    return render_template('nuevo_informe.html', e=e)


@app.route('/ejecuciones/<int:ejecucion_id>/informe/api', methods=['POST'])
@login_required
def api_generar_informe(ejecucion_id):
    if session.get('user_rol') not in ('inspector', 'administrador'):
        return jsonify({"error": "No autorizado"}), 403

    try:
        data = request.get_json()
        resultado = generarInforme(
            ejecucion_id, data['elaborado_por'], data['conclusion'],
            data.get('cantidad_merma_kg'), data.get('observaciones', '')
        )
        if isinstance(resultado, dict) and resultado.get('error'):
            return jsonify(resultado), resultado.get('status', 400)
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ════════════════════════════════════════════════════════════════════════════
#  MÓDULO NUEVO: ALERTAS
# ════════════════════════════════════════════════════════════════════════════
@app.route('/alertas')
@login_required
def api_alertas():
    try:
        rol = request.args.get('rol', '')
        estado = request.args.get('estado', '')
        nivel = request.args.get('nivel', '')
        return jsonify(listarAlertas(rol=rol, estado=estado, nivel=nivel))
    except Exception:
        return jsonify([])


@app.route('/alertas/<int:alerta_id>', methods=['PATCH'])
@login_required
def api_actualizar_alerta(alerta_id):
    try:
        data = request.get_json()
        actualizarEstadoAlerta(alerta_id, data.get('estado', 'vista'))
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ════════════════════════════════════════════════════════════════════════════
#  MÓDULO NUEVO: GERENCIA
# ════════════════════════════════════════════════════════════════════════════
@app.route('/gerencia')
@login_required
def gerencia():
    try:
        return render_template('gerencia.html', panel=panelGerencia())
    except Exception:
        abort(500)


@app.route('/incidencias/<int:incidencia_id>/escalar', methods=['POST'])
@login_required
@rol_requerido('supervisor_produccion', 'administrador')
def api_escalar_incidencia(incidencia_id):
    try:
        data = request.get_json()
        resultado = escalarIncidencia(incidencia_id, data.get('escalado_por', session.get('user_nombre', '')))
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/decisiones-gerencia/<int:dg_id>', methods=['PATCH'])
@login_required
def api_decidir_gerencia(dg_id):
    if session.get('user_rol') not in ('gerente_general', 'administrador'):
        return jsonify({"error": "No autorizado"}), 403

    try:
        data = request.get_json()
        decidirIncidencia(dg_id, data['gerente'], data['decision'],
                          data.get('accion_autorizada', ''))
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    app.run(debug=False)
