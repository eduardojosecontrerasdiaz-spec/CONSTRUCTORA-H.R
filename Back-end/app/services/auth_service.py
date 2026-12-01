import os
import re
import secrets
import logging
from datetime import datetime, timezone, timedelta
import jwt
from flask import current_app
from werkzeug.security import generate_password_hash, check_password_hash

from app.config.database import db
from app.models.usuario import Usuario
from app.models.rol import Rol
from app.models.codigo_recuperacion import CodigoRecuperacion

logger = logging.getLogger(__name__)

ROLES_ADMINISTRATIVOS = {"administrador", "jefe", "admin"}
ROLES_SUPERVISION = {"supervisor", "ingeniero"}


def es_admin(usuario):
    if not usuario or not usuario.rol:
        return False
    return usuario.rol.nombre.strip().lower() in ROLES_ADMINISTRATIVOS


def es_supervisor_o_ingeniero(usuario):
    if not usuario or not usuario.rol:
        return False
    return usuario.rol.nombre.strip().lower() in ROLES_SUPERVISION


def generar_token(usuario):
    secret = current_app.config.get("SECRET_KEY")
    if not secret:
        raise RuntimeError("No se puede generar token sin SECRET_KEY configurada.")
    expiracion = datetime.now(timezone.utc) + timedelta(days=1)
    payload = {
        "id_usuario": usuario.id_usuario,
        "correo": usuario.correo,
        "nombre": f"{usuario.nombre} {usuario.apellido}",
        "rol": usuario.rol.nombre if usuario.rol else "",
        "exp": expiracion
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def registrar_usuario(data, es_registro_publico=True, usuario_creador=None):
    """
    Registra un nuevo usuario en el sistema.
    En registro público (es_registro_publico=True):
      - NUNCA se permite asignar roles administrativos (Jefe/Administrador).
      - No se confía en 'id_rol' ni en 'rol' provistos por el usuario.
      - Se asigna obligatoriamente el rol básico permitido: 'Operador' (o rol no administrativo por defecto).
      - Si la base de datos no tiene roles cargados, se aborta sin crear administradores automáticos.
    En registro administrativo (es_registro_publico=False):
      - Exige que usuario_creador sea Jefe o Administrador.
    """
    if not isinstance(data, dict):
        raise ValueError("Datos de usuario inválidos.")

    nombre = str(data.get("nombre", "")).strip()
    apellido = str(data.get("apellido", "")).strip()
    correo = str(data.get("correo", "")).strip().lower()
    contrasena = str(data.get("contrasena", ""))

    if not nombre or not apellido:
        raise ValueError("El nombre y el apellido son requeridos.")
    if not correo or "@" not in correo or "." not in correo.split("@")[-1]:
        raise ValueError("El correo electrónico no es válido.")
    if len(contrasena) < 6:
        raise ValueError("La contraseña debe tener al menos 6 caracteres.")

    if Usuario.query.filter_by(correo=correo).first():
        raise ValueError("Ya existe un usuario registrado con este correo electrónico.")

    # Resolución y protección de roles
    if es_registro_publico:
        # En registro público no se permite elevación de privilegios
        # Si el usuario intentó enviar un rol administrativo explícito, rechazarlo
        rol_solicitado = str(data.get("rol", "")).strip().lower()
        id_rol_solicitado = data.get("id_rol")

        if rol_solicitado in ROLES_ADMINISTRATIVOS or any(r in rol_solicitado for r in ["jefe", "admin", "administrador"]):
            raise ValueError("No está autorizado para registrarse con privilegios administrativos.")

        id_rol_num = None
        if id_rol_solicitado is not None and str(id_rol_solicitado).strip() != "":
            try:
                id_rol_num = int(id_rol_solicitado)
            except (ValueError, TypeError):
                id_rol_num = None

        if id_rol_num is not None:
            rol_obj = db.session.get(Rol, id_rol_num)
            if rol_obj and (rol_obj.nombre.strip().lower() in ROLES_ADMINISTRATIVOS or any(r in rol_obj.nombre.strip().lower() for r in ["jefe", "admin", "administrador"])):
                raise ValueError("No está autorizado para registrarse con privilegios administrativos.")

        # Asignar estrictamente el rol básico 'Operador'
        rol = Rol.query.filter(Rol.nombre.ilike("operador")).first()

        if not rol:
            # Nunca auto-crear Administrador ni asignar primer rol disponible arbitrariamente en registro público
            raise RuntimeError(
                "Error de configuración del sistema: el rol 'Operador' no está configurado. "
                "Debe inicializarse el sistema mediante seed antes de habilitar el registro público."
            )
    else:
        # Creación administrativa por un usuario autorizado
        if not usuario_creador or not es_admin(usuario_creador):
            raise PermissionError("Solo un Administrador o Jefe puede crear usuarios con roles específicos.")

        id_rol = data.get("id_rol")
        rol_nombre = data.get("rol")
        if id_rol:
            try:
                rol = db.session.get(Rol, int(id_rol))
            except (ValueError, TypeError):
                rol = None
        elif rol_nombre:
            rol = Rol.query.filter_by(nombre=str(rol_nombre).strip()).first()
        else:
            rol = Rol.query.filter_by(nombre="Operador").first() or Rol.query.first()

        if not rol:
            raise ValueError("El rol especificado para el nuevo usuario no existe.")

    try:
        nuevo_usuario = Usuario(
            id_rol=rol.id_rol,
            nombre=nombre,
            apellido=apellido,
            correo=correo,
            contrasena=generate_password_hash(contrasena),
            estado=True,
            fecha_creacion=datetime.now(timezone.utc)
        )
        db.session.add(nuevo_usuario)
        db.session.commit()
        return nuevo_usuario
    except Exception:
        db.session.rollback()
        logger.exception("Fallo al persistir nuevo usuario en registrar_usuario")
        raise


def autenticar_usuario(correo, contrasena):
    """
    Autentica al usuario identificándolo exclusivamente por su correo electrónico
    o por su alias institucional (@constructora-hr.com).
    Verifica la contraseña únicamente contra el hash almacenado mediante check_password_hash.
    No admite búsqueda por nombre de rol ni atajos/claves derivadas.
    """
    if not correo or not contrasena:
        raise ValueError("Debe ingresar correo y contraseña.")

    correo_limpio = str(correo).strip().lower()
    contrasena_str = str(contrasena)

    if not correo_limpio or not contrasena_str:
        raise ValueError("Debe ingresar correo y contraseña.")

    # 1. Búsqueda por correo directo
    usuario = Usuario.query.filter_by(correo=correo_limpio).first()

    # 2. Búsqueda por alias institucional si no incluye dominio con '@'
    if not usuario and "@" not in correo_limpio:
        usuario = Usuario.query.filter_by(correo=f"{correo_limpio}@constructora-hr.com").first()

    # Si no se encuentra usuario por correo o alias institucional, rechazar inmediatamente
    if not usuario:
        raise ValueError("Credenciales inválidas.")

    # Verificación criptográfica estricta sin atajos ni claves alternativas
    if not check_password_hash(usuario.contrasena, contrasena_str):
        raise ValueError("Credenciales inválidas.")

    if not usuario.estado:
        raise ValueError("Esta cuenta de usuario ha sido desactivada.")

    token = generar_token(usuario)
    return {
        "token": token,
        "usuario": usuario.to_dict()
    }


def _verificar_token_google(credential, request_transport=None):
    """
    Verifica criptográficamente el ID Token emitido por Google Identity Services.
    Importa google.oauth2.id_token y google.auth.transport.requests manteniendo la
    verificación criptográfica de firma, emisor, audiencia, expiración y email_verified.
    Si GOOGLE_CLIENT_ID no está configurado, desactiva esa opción de manera segura explicando el requisito.
    """
    if not credential or not isinstance(credential, str) or not credential.strip():
        raise ValueError("Debe proporcionar un token de credencial de Google (ID Token) auténtico.")

    token_limpio = credential.strip()
    client_id = current_app.config.get("GOOGLE_CLIENT_ID") or os.getenv("GOOGLE_CLIENT_ID")

    # Si GOOGLE_CLIENT_ID no está configurado, desactiva esa opción de manera segura explicando el requisito
    if not client_id:
        raise ValueError(
            "La autenticación con Google no está configurada en el servidor (GOOGLE_CLIENT_ID no configurado). "
            "Por seguridad, el acceso con Google está desactivado hasta que se configure un Client ID válido."
        )

    try:
        from google.oauth2 import id_token
        from google.auth.transport import requests as google_requests
    except ImportError:
        raise ValueError(
            "Módulo criptográfico de verificación de Google no disponible en el servidor. "
            "El inicio de sesión con Google requiere la biblioteca google-auth."
        )

    try:
        transport = request_transport or google_requests.Request()
        idinfo = id_token.verify_oauth2_token(token_limpio, transport, audience=client_id)

        emisor = idinfo.get("iss")
        if emisor not in ("accounts.google.com", "https://accounts.google.com"):
            raise ValueError("Emisor del token de Google no válido.")

        if not idinfo.get("email_verified", False):
            raise ValueError("El correo de Google debe estar verificado.")

        return idinfo
    except ValueError:
        raise
    except Exception as e:
        raise ValueError(f"Fallo en la verificación criptográfica del token de Google: {str(e)}")


def autenticar_o_registrar_con_google(datos):
    """
    Autentica o registra un usuario mediante un ID Token verificado de Google.
    NUNCA confía en correos, nombres o roles provistos directamente en el payload.
    Si el usuario no existe, se le asigna ÚNICAMENTE el rol básico 'Operador'.
    """
    if not isinstance(datos, dict):
        raise ValueError("Datos de autenticación con Google inválidos.")

    credential = datos.get("credential") or datos.get("id_token")
    if not credential:
        raise ValueError("Se requiere una credencial válida de Google (ID Token).")

    # 1. Verificación criptográfica obligatoria
    claims = _verificar_token_google(credential)

    correo_verificado = str(claims.get("email", "")).strip().lower()
    if not correo_verificado or "@" not in correo_verificado:
        raise ValueError("El token de Google no contiene una dirección de correo válida.")

    # 2. Protección contra manipulación de roles en datos recibidos
    rol_solicitado = str(datos.get("rol", "")).strip().lower()
    id_rol_solicitado = datos.get("id_rol")

    if rol_solicitado in ROLES_ADMINISTRATIVOS or any(r in rol_solicitado for r in ["jefe", "admin", "administrador"]):
        raise ValueError("No está autorizado para registrarse con privilegios administrativos.")

    id_rol_num = None
    if id_rol_solicitado is not None and str(id_rol_solicitado).strip() != "":
        try:
            id_rol_num = int(id_rol_solicitado)
        except (ValueError, TypeError):
            id_rol_num = None

    if id_rol_num is not None:
        rol_obj = db.session.get(Rol, id_rol_num)
        if rol_obj and (rol_obj.nombre.strip().lower() in ROLES_ADMINISTRATIVOS or any(r in rol_obj.nombre.strip().lower() for r in ["jefe", "admin", "administrador"])):
            raise ValueError("No está autorizado para registrarse con privilegios administrativos.")

    # 3. Comprobar si el usuario ya existe en base de datos
    usuario = Usuario.query.filter_by(correo=correo_verificado).first()
    if usuario:
        if not usuario.estado:
            raise ValueError("Esta cuenta de usuario ha sido desactivada en el sistema.")

        token = generar_token(usuario)
        return {
            "token": token,
            "usuario": usuario.to_dict(),
            "nuevo": False,
            "mensaje": f"Bienvenido nuevamente, {usuario.nombre}."
        }

    # 4. Usuario nuevo: Asignar obligatoriamente rol básico 'Operador' (nunca Admin ni Jefe)
    rol = Rol.query.filter(Rol.nombre.ilike("operador")).first()

    if not rol:
        raise RuntimeError(
            "Error de configuración del sistema: el rol 'Operador' no está configurado. "
            "Debe inicializarse el sistema mediante seed antes de habilitar el registro público."
        )

    nombre_claim = str(claims.get("given_name") or claims.get("name") or claims.get("nombre") or "").strip()
    apellido_claim = str(claims.get("family_name") or claims.get("apellido") or "").strip()

    if not nombre_claim:
        alias = correo_verificado.split("@")[0].replace(".", " ").replace("_", " ").title()
        parts = alias.split(" ", 1)
        nombre_claim = parts[0] if parts else "Usuario"
        if not apellido_claim:
            apellido_claim = parts[1] if len(parts) > 1 else "Google"

    if not apellido_claim:
        apellido_claim = "Google"

    contrasena_aleatoria = secrets.token_urlsafe(32)

    try:
        nuevo_usuario = Usuario(
            id_rol=rol.id_rol,
            nombre=nombre_claim,
            apellido=apellido_claim,
            correo=correo_verificado,
            contrasena=generate_password_hash(contrasena_aleatoria),
            estado=True,
            fecha_creacion=datetime.now(timezone.utc)
        )
        db.session.add(nuevo_usuario)
        db.session.commit()

        token = generar_token(nuevo_usuario)
        return {
            "token": token,
            "usuario": nuevo_usuario.to_dict(),
            "nuevo": True,
            "mensaje": f"Usuario registrado exitosamente con Google. Rol asignado: {rol.nombre}."
        }
    except Exception:
        db.session.rollback()
        logger.exception("Error al crear usuario nuevo de Google")
        raise


# =========================================================================
# RF02 — RECUPERACIÓN DE CONTRASEÑA ASISTIDA POR ADMINISTRADOR
# =========================================================================

MAX_INTENTOS_RECUPERACION = 5


def solicitar_recuperacion_contrasena(correo):
    """
    Genera un código seguro temporal de 6 dígitos con hash criptográfico para recuperación asistida.
    El código se almacena exclusivamente en forma de hash en base de datos (nunca en texto plano).
    La entrega se realiza de forma asistida a través del Administrador mediante notificación interna,
    sin afirmar ni depender de envío automático por correo electrónico (SMTP).
    """
    correo_limpio = str(correo or "").strip().lower()
    if not correo_limpio or "@" not in correo_limpio:
        raise ValueError("Debe ingresar un correo electrónico válido.")

    usuario = Usuario.query.filter_by(correo=correo_limpio).first()
    # Mensaje uniforme para prevenir ataques de enumeración de usuarios
    mensaje_uniforme = (
        "Si el correo electrónico se encuentra registrado en el sistema, "
        "se ha generado una solicitud de recuperación asistida. "
        "Por motivos de seguridad corporativa, contacte al Administrador del sistema "
        "para recibir su código de verificación temporal."
    )

    if not usuario or not usuario.estado:
        return {"mensaje": mensaje_uniforme, "solicitado": True}

    # Desactivar códigos anteriores no utilizados
    codigos_previos = CodigoRecuperacion.query.filter_by(
        id_usuario=usuario.id_usuario,
        utilizado=False
    ).all()
    for cp in codigos_previos:
        cp.utilizado = True

    # Generar código criptográfico de 6 dígitos y almacenarlo hasheado
    codigo_seguro = f"{secrets.randbelow(900000) + 100000}"
    codigo_hasheado = generate_password_hash(codigo_seguro)
    fecha_exp = datetime.now(timezone.utc) + timedelta(minutes=15)

    try:
        nuevo_codigo = CodigoRecuperacion(
            id_usuario=usuario.id_usuario,
            codigo=codigo_hasheado,
            intentos_fallidos=0,
            fecha_expiracion=fecha_exp,
            utilizado=False
        )
        db.session.add(nuevo_codigo)
        db.session.commit()

        # Log informativo seguro: NUNCA imprimir códigos de recuperación, tokens ni contraseñas en logs
        logger.info(f"[RECUPERACIÓN] Solicitud de código procesada para usuario ID {usuario.id_usuario} (Vence: {fecha_exp})")

        # Notificación exclusiva a usuarios Administradores activos para entrega asistida
        try:
            from app.services.notificacion_service import crear_notificacion
            admins_activos = (
                Usuario.query.join(Rol)
                .filter(
                    Rol.nombre.in_(["Administrador", "admin", "Jefe", "jefe"]),
                    Usuario.estado == True
                )
                .all()
            )
            for admin in admins_activos:
                crear_notificacion(
                    id_usuario=admin.id_usuario,
                    tipo="recuperacion",
                    mensaje=(
                        f"Solicitud de restablecimiento de contraseña para {usuario.nombre} {usuario.apellido} "
                        f"({usuario.correo}). Código temporal de verificación: {codigo_seguro} (Válido por 15 minutos). "
                        "Mecanismo de entrega asistida: El Administrador debe verificar la identidad del solicitante "
                        "y suministrarle este código fuera de banda (sin envío automático por correo)."
                    ),
                    canal="sistema"
                )
        except Exception as notif_err:
            logger.warning(f"Aviso al emitir notificación a administradores: {notif_err}")

        return {
            "mensaje": mensaje_uniforme,
            "solicitado": True,
            # En modo de prueba automatizada se expone para verificación interna de tests
            "codigo_dev": codigo_seguro if current_app.config.get("TESTING") else None
        }
    except Exception:
        db.session.rollback()
        logger.exception("Error al registrar código de recuperación")
        raise


def _obtener_codigo_activo_valido(usuario, cod_limpio):
    """
    Localiza el código de recuperación activo más reciente del usuario,
    verifica el hash, la expiración (15 min) y controla el límite de intentos fallidos.
    """
    ahora = datetime.now(timezone.utc)

    # 1. Obtener el código activo más reciente
    registro_activo = (
        CodigoRecuperacion.query
        .filter_by(id_usuario=usuario.id_usuario, utilizado=False)
        .order_by(CodigoRecuperacion.id_codigo.desc())
        .first()
    )

    if not registro_activo:
        # Verificar si coincide con algún código ya utilizado para emitir mensaje explicativo
        codigos_usados = (
            CodigoRecuperacion.query
            .filter_by(id_usuario=usuario.id_usuario, utilizado=True)
            .order_by(CodigoRecuperacion.id_codigo.desc())
            .limit(5)
            .all()
        )
        for cu in codigos_usados:
            coincide_usado = False
            try:
                if check_password_hash(cu.codigo, cod_limpio):
                    coincide_usado = True
            except Exception:
                pass
            if not coincide_usado and cu.codigo == cod_limpio:
                coincide_usado = True
            if coincide_usado:
                raise ValueError("El código de verificación ya ha sido utilizado.")

        raise ValueError("El código de verificación es inválido o no existe.")

    # 2. Control de expiración (15 minutos)
    fecha_exp = registro_activo.fecha_expiracion
    if fecha_exp.tzinfo is None:
        fecha_exp = fecha_exp.replace(tzinfo=timezone.utc)

    if fecha_exp < ahora:
        registro_activo.utilizado = True
        db.session.commit()
        raise ValueError("El código de verificación ha expirado. Solicite uno nuevo.")

    # 3. Control de intentos fallidos máximos (brute-force defense)
    if registro_activo.intentos_fallidos >= MAX_INTENTOS_RECUPERACION:
        registro_activo.utilizado = True
        db.session.commit()
        raise ValueError("Se ha superado el número máximo de intentos fallidos permitidos. El código ha sido invalidado por seguridad.")

    # 4. Comprobación segura contra el hash (o texto plano para retrocompatibilidad)
    coincide = False
    try:
        if check_password_hash(registro_activo.codigo, cod_limpio):
            coincide = True
    except Exception:
        pass
    if not coincide and registro_activo.codigo == cod_limpio:
        coincide = True

    if not coincide:
        registro_activo.intentos_fallidos += 1
        if registro_activo.intentos_fallidos >= MAX_INTENTOS_RECUPERACION:
            registro_activo.utilizado = True
        db.session.commit()

        # Si no coincidió con el activo, verificar si pertenecía a un código anterior ya utilizado
        codigos_usados = (
            CodigoRecuperacion.query
            .filter_by(id_usuario=usuario.id_usuario, utilizado=True)
            .order_by(CodigoRecuperacion.id_codigo.desc())
            .limit(5)
            .all()
        )
        for cu in codigos_usados:
            coincide_usado = False
            try:
                if check_password_hash(cu.codigo, cod_limpio):
                    coincide_usado = True
            except Exception:
                pass
            if not coincide_usado and cu.codigo == cod_limpio:
                coincide_usado = True
            if coincide_usado:
                raise ValueError("El código de verificación ya ha sido utilizado.")

        raise ValueError("El código de verificación es inválido.")

    return registro_activo


def verificar_codigo_recuperacion(correo, codigo):
    """
    Valida la vigencia y no-utilización del código de recuperación comprobando su hash y tasa de intentos.
    """
    correo_limpio = str(correo or "").strip().lower()
    cod_limpio = str(codigo or "").strip()

    if not correo_limpio or not cod_limpio:
        raise ValueError("Debe proporcionar el correo y el código de verificación.")

    usuario = Usuario.query.filter_by(correo=correo_limpio).first()
    if not usuario:
        raise ValueError("El código de verificación es inválido o ha expirado.")

    _obtener_codigo_activo_valido(usuario, cod_limpio)

    return {
        "valido": True,
        "mensaje": "Código de verificación válido."
    }


def restablecer_contrasena(correo, codigo, nueva_contrasena):
    """
    Restablece la contraseña tras verificar el código mediante hash y actualización atómica en base de datos.
    Previene reutilización concurrente asegurando uso único mediante UPDATE condicional.
    """
    if not nueva_contrasena or len(str(nueva_contrasena)) < 6:
        raise ValueError("La nueva contraseña debe tener al menos 6 caracteres.")

    correo_limpio = str(correo or "").strip().lower()
    cod_limpio = str(codigo or "").strip()

    if not correo_limpio or not cod_limpio:
        raise ValueError("Debe proporcionar el correo y el código de verificación.")

    usuario = Usuario.query.filter_by(correo=correo_limpio).first()
    if not usuario:
        raise ValueError("El código de verificación es inválido o ha expirado.")

    registro_codigo = _obtener_codigo_activo_valido(usuario, cod_limpio)

    try:
        # Actualización atómica condicional: evita condiciones de carrera y reutilización concurrente
        filas_afectadas = db.session.query(CodigoRecuperacion).filter(
            CodigoRecuperacion.id_codigo == registro_codigo.id_codigo,
            CodigoRecuperacion.utilizado == False
        ).update({"utilizado": True})

        if filas_afectadas != 1:
            db.session.rollback()
            raise ValueError("El código de verificación ya ha sido utilizado o está siendo procesado de forma concurrente.")

        usuario.contrasena = generate_password_hash(str(nueva_contrasena))
        db.session.commit()
        return {
            "mensaje": "Contraseña restablecida exitosamente. Ya puede iniciar sesión con su nueva clave."
        }
    except Exception:
        db.session.rollback()
        logger.exception("Error al restablecer contraseña")
        raise


def obtener_usuario_por_id(id_usuario):
    usuario = db.session.get(Usuario, id_usuario)
    if not usuario:
        raise ValueError("Usuario no encontrado.")
    return usuario


def obtener_roles_activos():
    roles = Rol.query.filter_by(estado=True).all()
    return [
        {
            "id_rol": r.id_rol,
            "nombre": r.nombre,
            "descripcion": r.descripcion
        }
        for r in roles
    ]
