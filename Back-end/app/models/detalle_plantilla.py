from app.config.database import db


class DetallePlantilla(db.Model):
    __tablename__ = "detalle_plantilla"

    id_detalle_plantilla = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True
    )

    id_plantilla = db.Column(
        db.Integer,
        db.ForeignKey("plantilla.id_plantilla"),
        nullable=False
    )

    id_material = db.Column(
        db.Integer,
        db.ForeignKey("material.id_material"),
        nullable=False
    )

    cantidad = db.Column(
        db.Numeric(12, 4),
        nullable=False
    )

    precio_unitario = db.Column(
        db.Numeric(14, 2),
        nullable=False
    )

    subtotal = db.Column(
        db.Numeric(14, 2),
        nullable=False,
        default=0
    )

    plantilla = db.relationship(
        "Plantilla",
        back_populates="detalles"
    )

    material = db.relationship(
        "Material",
        back_populates="detalles_plantilla"
    )

    def to_dict(self):
        return {
            "id_detalle_plantilla": self.id_detalle_plantilla,
            "id_plantilla": self.id_plantilla,
            "id_material": self.id_material,
            "material_nombre": self.material.nombre if self.material else None,
            "unidad_medida": self.material.unidad_medida if self.material else None,
            "precio_material_actual": float(self.material.precio_material) if self.material and self.material.precio_material is not None else 0.0,
            "cantidad_por_m2": float(self.cantidad) if self.cantidad is not None else 0.0,
            "precio_unitario": float(self.precio_unitario) if self.precio_unitario is not None else 0.0,
            "subtotal": float(self.subtotal) if self.subtotal is not None else 0.0
        }
