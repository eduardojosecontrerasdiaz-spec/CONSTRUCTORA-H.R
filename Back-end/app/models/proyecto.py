from datetime import datetime, timezone

from app.config.database import db


class Proyecto(db.Model):
    __tablename__ = "proyecto"

    id_proyecto = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True
    )

    id_usuario = db.Column(
        db.Integer,
        db.ForeignKey("usuario.id_usuario"),
        nullable=False
    )

    id_cliente = db.Column(
        db.Integer,
        db.ForeignKey("cliente.id_cliente"),
        nullable=True
    )

    nombre = db.Column(
        db.String(150),
        nullable=False
    )

    descripcion = db.Column(
        db.String(500),
        nullable=True
    )

    # Columna histórica/fallback para preservar datos existentes
    cliente = db.Column(
        db.String(150),
        nullable=True
    )

    ubicacion = db.Column(
        db.String(255),
        nullable=True
    )

    area_m2 = db.Column(
        db.Numeric(10, 2),
        nullable=True,
        default=0.0
    )

    estado = db.Column(
        db.String(50),
        nullable=False,
        default="activo"
    )

    fecha_creacion = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    usuario = db.relationship(
        "Usuario",
        back_populates="proyectos"
    )

    cliente_relacion = db.relationship(
        "Cliente",
        back_populates="proyectos"
    )

    presupuestos = db.relationship(
        "Presupuesto",
        back_populates="proyecto"
    )

    ingresos = db.relationship(
        "Ingreso",
        back_populates="proyecto"
    )

    egresos = db.relationship(
        "Egreso",
        back_populates="proyecto"
    )

    def to_dict(self):
        cliente_nombre = (
            self.cliente_relacion.nombre
            if self.cliente_relacion
            else (self.cliente or "Sin cliente")
        )
        usuario_nombre = (
            f"{self.usuario.nombre} {self.usuario.apellido or ''}".strip()
            if self.usuario
            else None
        )
        usuario_rol = self.usuario.rol.nombre if (self.usuario and self.usuario.rol) else None

        return {
            "id_proyecto": self.id_proyecto,
            "id_usuario": self.id_usuario,
            "usuario_responsable": usuario_nombre,
            "usuario_rol": usuario_rol,
            "usuario_relacion": (
                {
                    "id_usuario": self.usuario.id_usuario,
                    "nombre": usuario_nombre,
                    "correo": self.usuario.correo,
                    "rol": usuario_rol,
                }
                if self.usuario
                else None
            ),
            "id_cliente": self.id_cliente,
            "nombre": self.nombre,
            "descripcion": self.descripcion,
            "cliente": cliente_nombre,
            "cliente_nombre": cliente_nombre,
            "cliente_relacion": (
                {
                    "id_cliente": self.cliente_relacion.id_cliente,
                    "nombre": self.cliente_relacion.nombre,
                    "numero_documento": self.cliente_relacion.numero_documento,
                    "telefono": self.cliente_relacion.telefono,
                    "correo": self.cliente_relacion.correo,
                }
                if self.cliente_relacion
                else None
            ),
            "ubicacion": self.ubicacion,
            "area_m2": float(self.area_m2) if self.area_m2 is not None else 0.0,
            "estado": self.estado,
            "fecha_creacion": self.fecha_creacion.isoformat() if self.fecha_creacion else None,
            "total_presupuestos": len(self.presupuestos) if self.presupuestos else 0,
        }
