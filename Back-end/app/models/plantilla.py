from datetime import datetime, timezone

from app.config.database import db


class Plantilla(db.Model):
    __tablename__ = "plantilla"

    id_plantilla = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True
    )

    id_usuario = db.Column(
        db.Integer,
        db.ForeignKey("usuario.id_usuario"),
        nullable=False
    )

    nombre = db.Column(
        db.String(150),
        nullable=False,
        unique=True
    )

    descripcion = db.Column(
        db.String(500),
        nullable=True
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

    usuario = db.relationship(
        "Usuario",
        back_populates="plantillas"
    )

    detalles = db.relationship(
        "DetallePlantilla",
        back_populates="plantilla",
        cascade="all, delete-orphan"
    )

    def to_dict(self):
        return {
            "id_plantilla": self.id_plantilla,
            "id_usuario": self.id_usuario,
            "nombre": self.nombre,
            "descripcion": self.descripcion,
            "estado": self.estado,
            "fecha_creacion": self.fecha_creacion.isoformat() if self.fecha_creacion else None,
            "detalles": [d.to_dict() for d in self.detalles] if self.detalles else []
        }
