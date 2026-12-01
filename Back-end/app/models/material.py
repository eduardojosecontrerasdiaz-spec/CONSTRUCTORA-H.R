from datetime import datetime, timezone

from app.config.database import db


class Material(db.Model):
    __tablename__ = "material"

    id_material = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True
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

    unidad_medida = db.Column(
        db.String(50),
        nullable=False
    )
    
    precio_material = db.Column(
        db.Numeric(12, 2),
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

    detalles_presupuesto = db.relationship(
        "DetallePresupuesto",
        back_populates="material"
    )

    detalles_version_presupuesto = db.relationship(
        "DetalleVersionPresupuesto",
        back_populates="material"
    )

    detalles_plantilla = db.relationship(
        "DetallePlantilla",
        back_populates="material"
    )

    materiales_proveedores = db.relationship(
        "MaterialProveedor",
        back_populates="material",
        cascade="save-update, merge"
    )

    def to_dict(self):
        # Obtener el último precio registrado de proveedor si existe
        ultimo_precio_proveedor = None
        proveedor_nombre = None
        proveedores_dict = {}

        if self.materiales_proveedores:
            prov = self.materiales_proveedores[0]
            proveedor_nombre = prov.proveedor
            if prov.historial_precios:
                ultimo_hist = prov.historial_precios[-1]
                ultimo_precio_proveedor = float(ultimo_hist.precio)

            for p in self.materiales_proveedores:
                if p.activo:
                    u_hist = p.historial_precios[-1] if p.historial_precios else None
                    proveedores_dict[p.proveedor] = {
                        "id_material_proveedor": p.id_material_proveedor,
                        "proveedor": p.proveedor,
                        "sku": p.sku,
                        "nombre_producto": p.nombre_producto,
                        "marca": p.marca,
                        "enlace": p.enlace or (u_hist.enlace if u_hist else None),
                        "precio": float(u_hist.precio) if u_hist else None,
                        "precio_lista": float(u_hist.precio_lista) if (u_hist and u_hist.precio_lista) else None,
                        "vendedor": u_hist.vendedor if u_hist else None,
                        "fecha_consulta": u_hist.fecha_consulta.isoformat() if u_hist else None
                    }

        return {
            "id_material": self.id_material,
            "nombre": self.nombre,
            "descripcion": self.descripcion,
            "unidad_medida": self.unidad_medida,
            "precio_material": float(self.precio_material) if self.precio_material is not None else 0.0,
            "estado": self.estado,
            "fecha_creacion": self.fecha_creacion.isoformat() if self.fecha_creacion else None,
            "proveedor": proveedor_nombre,
            "precio_proveedor": ultimo_precio_proveedor,
            "proveedores": proveedores_dict,
        }
