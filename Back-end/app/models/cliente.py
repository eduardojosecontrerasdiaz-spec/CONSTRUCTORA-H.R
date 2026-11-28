from datetime import datetime, timezone

from app.config.database import db


class Cliente(db.Model):
    __tablename__ = "cliente"

    id_cliente = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True
    )

    id_usuario = db.Column(
        db.Integer,
        db.ForeignKey("usuario.id_usuario"),
        nullable=True
    )

    nombre = db.Column(
        db.String(150),
        nullable=False
    )

    tipo_cliente = db.Column(
        db.String(50),
        nullable=False,
        default="persona"  # "persona" o "empresa"
    )

    tipo_documento = db.Column(
        db.String(20),
        nullable=False,
        default="CC"  # CC, NIT, CE, DNI, Pasaporte
    )

    numero_documento = db.Column(
        db.String(50),
        nullable=False,
        unique=True
    )

    telefono = db.Column(
        db.String(50),
        nullable=True
    )

    correo = db.Column(
        db.String(150),
        nullable=True
    )

    direccion = db.Column(
        db.String(255),
        nullable=True
    )

    ciudad = db.Column(
        db.String(100),
        nullable=True
    )

    estado = db.Column(
        db.String(50),
        nullable=False,
        default="activo"  # "activo" o "inactivo"
    )

    notas = db.Column(
        db.String(500),
        nullable=True
    )

    fecha_creacion = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    usuario = db.relationship(
        "Usuario",
        backref="clientes",
        lazy=True
    )

    proyectos = db.relationship(
        "Proyecto",
        back_populates="cliente_relacion",
        lazy=True
    )

    def to_dict(self):
        return {
            "id_cliente": self.id_cliente,
            "id_usuario": self.id_usuario,
            "nombre": self.nombre,
            "tipo_cliente": self.tipo_cliente,
            "tipo_documento": self.tipo_documento,
            "numero_documento": self.numero_documento,
            "telefono": self.telefono,
            "correo": self.correo,
            "direccion": self.direccion,
            "ciudad": self.ciudad,
            "estado": self.estado,
            "notas": self.notas,
            "total_proyectos": len(self.proyectos) if self.proyectos else 0,
            "fecha_creacion": self.fecha_creacion.isoformat() if self.fecha_creacion else None
        }
