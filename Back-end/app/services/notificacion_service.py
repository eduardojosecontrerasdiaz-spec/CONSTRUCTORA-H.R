from datetime import datetime, timezone
from app.config.database import db
from app.models.notificacion import Notificacion


def crear_notificacion(id_usuario, tipo, mensaje, canal="sistema"):
    """Crea un registro de notificación en el sistema."""
    if not id_usuario:
        raise ValueError("El identificador de usuario es obligatorio.")
    if not tipo or not str(tipo).strip():
        raise ValueError("El tipo de notificación es obligatorio.")
    if not mensaje or not str(mensaje).strip():
        raise ValueError("El mensaje de notificación es obligatorio.")

    notificacion = Notificacion(
        id_usuario=int(id_usuario),
        tipo=str(tipo).strip()[:50],
        mensaje=str(mensaje).strip()[:500],
        canal=str(canal).strip()[:50],
        estado=False,
        fecha_creacion=datetime.now(timezone.utc)
    )
    db.session.add(notificacion)
    db.session.commit()
    return notificacion


def listar_notificaciones(id_usuario, solo_no_leidas=False):
    """Lista las notificaciones del usuario autenticado."""
    query = Notificacion.query.filter_by(id_usuario=int(id_usuario))
    if solo_no_leidas:
        query = query.filter_by(estado=False)
    return query.order_by(Notificacion.id_notificacion.desc()).all()


def obtener_notificacion(id_notificacion, id_usuario):
    """Obtiene una notificación asegurando pertenencia al usuario solicitante."""
    notif = db.session.get(Notificacion, int(id_notificacion))
    if not notif:
        raise ValueError(f"Notificación con ID {id_notificacion} no encontrada.")
    if notif.id_usuario != int(id_usuario):
        raise PermissionError("No tiene permiso para consultar notificaciones de otros usuarios.")
    return notif


def marcar_como_leida(id_notificacion, id_usuario):
    """Marca una notificación como leída verificando pertenencia."""
    notif = obtener_notificacion(id_notificacion, id_usuario)
    notif.estado = True
    db.session.commit()
    return notif


def marcar_todas_como_leidas(id_usuario):
    """Marca todas las notificaciones pendientes del usuario como leídas."""
    notifs = Notificacion.query.filter_by(id_usuario=int(id_usuario), estado=False).all()
    for n in notifs:
        n.estado = True
    db.session.commit()
    return len(notifs)


def contar_no_leidas(id_usuario):
    """Retorna la cantidad de notificaciones no leídas del usuario."""
    return Notificacion.query.filter_by(id_usuario=int(id_usuario), estado=False).count()
