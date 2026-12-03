import re
from werkzeug.security import generate_password_hash
from app.config.database import db
from app.models.usuario import Usuario
from app.models.rol import Rol


EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def listar_usuarios(estado=None, id_rol=None):
    """Lista usuarios del sistema para administración."""
    query = Usuario.query
    if estado is not None:
        query = query.filter_by(estado=bool(estado))
    if id_rol is not None:
        query = query.filter_by(id_rol=int(id_rol))
    return query.order_by(Usuario.id_usuario.asc()).all()


def obtener_usuario_por_id(id_usuario):
    """Obtiene un usuario por su identificador."""
    try:
        id_u = int(id_usuario)
    except (ValueError, TypeError):
        raise ValueError("El identificador del usuario debe ser un número entero.")

    usuario = db.session.get(Usuario, id_u)
    if not usuario:
        raise ValueError(f"Usuario con ID {id_u} no encontrado.")
    return usuario


def crear_usuario_admin(data):
    """Crea un nuevo usuario asignado por un administrador."""
    if not isinstance(data, dict):
        raise ValueError("Los datos de usuario deben ser un objeto JSON.")

    nombre = data.get("nombre")
    apellido = data.get("apellido")
    correo = data.get("correo")
    contrasena = data.get("contrasena")
    id_rol = data.get("id_rol")
    rol_nombre = data.get("rol")

    if not nombre or not str(nombre).strip():
        raise ValueError("El nombre es obligatorio.")
    if not apellido or not str(apellido).strip():
        raise ValueError("El apellido es obligatorio.")
    if not correo or not str(correo).strip():
        raise ValueError("El correo es obligatorio.")
    if not contrasena or len(str(contrasena)) < 8:
        raise ValueError("La contraseña debe tener al menos 8 caracteres.")

    correo = str(correo).strip().lower()
    if not EMAIL_REGEX.match(correo):
        raise ValueError("El correo electrónico no tiene un formato válido.")

    # Resolver rol
    rol_obj = None
    if id_rol:
        rol_obj = db.session.get(Rol, int(id_rol))
    elif rol_nombre:
        rol_obj = Rol.query.filter(Rol.nombre.ilike(str(rol_nombre).strip())).first()

    if not rol_obj:
        raise ValueError("El rol especificado no existe en el sistema.")

    # Verificar si el correo ya existe
    existente = Usuario.query.filter_by(correo=correo).first()
    if existente:
        raise ValueError(f"Ya existe un usuario registrado con el correo '{correo}'.")

    try:
        nuevo_usuario = Usuario(
            nombre=str(nombre).strip()[:100],
            apellido=str(apellido).strip()[:100],
            correo=correo,
            contrasena=generate_password_hash(str(contrasena)),
            id_rol=rol_obj.id_rol,
            estado=bool(data.get("estado", True))
        )
        db.session.add(nuevo_usuario)
        db.session.commit()
        return nuevo_usuario
    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(f"Error al registrar usuario: {str(exc)}") from exc


def actualizar_usuario_admin(id_usuario, data):
    """Actualiza datos de un usuario por parte de un administrador."""
    usuario = obtener_usuario_por_id(id_usuario)

    if not isinstance(data, dict):
        raise ValueError("Los datos deben ser un objeto JSON.")

    if "nombre" in data and str(data["nombre"]).strip():
        usuario.nombre = str(data["nombre"]).strip()[:100]

    if "apellido" in data and str(data["apellido"]).strip():
        usuario.apellido = str(data["apellido"]).strip()[:100]

    if "correo" in data:
        nuevo_correo = str(data["correo"]).strip().lower()
        if not EMAIL_REGEX.match(nuevo_correo):
            raise ValueError("El correo electrónico no es válido.")
        if nuevo_correo != usuario.correo:
            duplicado = Usuario.query.filter_by(correo=nuevo_correo).first()
            if duplicado:
                raise ValueError(f"El correo '{nuevo_correo}' ya está en uso por otro usuario.")
            usuario.correo = nuevo_correo

    if "contrasena" in data and data["contrasena"]:
        if len(str(data["contrasena"])) < 8:
            raise ValueError("La nueva contraseña debe tener al menos 8 caracteres.")
        usuario.contrasena = generate_password_hash(str(data["contrasena"]))

    if "id_rol" in data and data["id_rol"]:
        rol_obj = db.session.get(Rol, int(data["id_rol"]))
        if not rol_obj:
            raise ValueError("El rol indicado no existe.")
        usuario.id_rol = rol_obj.id_rol
    elif "rol" in data and data["rol"]:
        rol_obj = Rol.query.filter(Rol.nombre.ilike(str(data["rol"]).strip())).first()
        if not rol_obj:
            raise ValueError("El rol indicado no existe.")
        usuario.id_rol = rol_obj.id_rol

    if "estado" in data:
        usuario.estado = bool(data["estado"])

    try:
        db.session.commit()
        return usuario
    except Exception as exc:
        db.session.rollback()
        raise RuntimeError(f"Error al actualizar usuario: {str(exc)}") from exc


def cambiar_estado_usuario(id_usuario, nuevo_estado):
    """Activa o desactiva la cuenta de un usuario."""
    usuario = obtener_usuario_por_id(id_usuario)
    usuario.estado = bool(nuevo_estado)
    db.session.commit()
    return usuario
