from functools import wraps
from flask import session, redirect, url_for, flash, request, g

from usuarioAD import validarCredenciales


def iniciarSesion(usuario, password):
    """Valida credenciales y, si son correctas, guarda al usuario en la sesión."""
    datos = validarCredenciales(usuario, password)
    if datos:
        session.clear()
        session['user_id']     = datos['id']
        session['user_nombre'] = datos['nombre_completo']
        session['user_usuario']= datos['usuario']
        session['user_rol']    = datos['rol']
        return True
    return False


def cerrarSesion():
    session.clear()


def usuarioActual():
    if 'user_id' not in session:
        return None
    return {
        'id': session['user_id'],
        'nombre_completo': session['user_nombre'],
        'usuario': session['user_usuario'],
        'rol': session['user_rol']
    }


def login_required(view):
    """Exige que haya una sesión iniciada para acceder a la ruta."""
    @wraps(view)
    def envoltura(*args, **kwargs):
        if 'user_id' not in session:
            flash('Debes iniciar sesión para continuar.', 'warning')
            return redirect(url_for('login', next=request.path))
        return view(*args, **kwargs)
    return envoltura


def rol_requerido(*roles_permitidos):
    """Exige sesión iniciada Y que el rol del usuario esté entre los permitidos.
       Uso: @rol_requerido('administrador')"""
    def decorador(view):
        @wraps(view)
        def envoltura(*args, **kwargs):
            if 'user_id' not in session:
                flash('Debes iniciar sesión para continuar.', 'warning')
                return redirect(url_for('login', next=request.path))
            if session.get('user_rol') not in roles_permitidos:
                flash('No tienes permisos para acceder a esta sección.', 'danger')
                return redirect(url_for('dashboard'))
            return view(*args, **kwargs)
        return envoltura
    return decorador
