from datetime import datetime, timezone

from app.config.database import db


class Usuario(db.Model):
    __tablename__ = "usuario"

    id_usuario = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True
    )

    id_rol = db.Column(
        db.Integer,
        db.ForeignKey("rol.id_rol"),
        nullable=False
    )

    nombre = db.Column(
        db.String(100),
        nullable=False
    )

    apellido = db.Column(
        db.String(100),
        nullable=False
    )

    correo = db.Column(
        db.String(150),
        nullable=False,
        unique=True
    )

    contrasena = db.Column(
        db.String(255),
        nullable=False
    )

    estado = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    fecha_creacion = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    rol = db.relationship(
        "Rol",
        back_populates="usuarios"
    )

    codigos_recuperacion = db.relationship(
        "CodigoRecuperacion",
        back_populates="usuario"
    )

    proyectos = db.relationship(
        "Proyecto",
        back_populates="usuario"
    )

    plantillas = db.relationship(
        "Plantilla",
        back_populates="usuario"
    )

    notificaciones = db.relationship(
        "Notificacion",
        back_populates="usuario"
    )

    auditorias = db.relationship(
        "Auditoria",
        back_populates="usuario"
    )

    def to_dict(self):
        return {
            "id_usuario": self.id_usuario,
            "id_rol": self.id_rol,
            "rol": self.rol.nombre if self.rol else None,
            "nombre": self.nombre,
            "apellido": self.apellido,
            "correo": self.correo,
            "estado": self.estado,
            "fecha_creacion": self.fecha_creacion.isoformat() if self.fecha_creacion else None,
        }
