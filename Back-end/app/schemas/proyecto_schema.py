from marshmallow import Schema, fields, validate, validates, ValidationError
from app.schemas.cliente_schema import ClienteSchema


ESTADOS_PROYECTO_PERMITIDOS = [
    "activo",
    "por-confirmar",
    "aprobado",
    "en_progreso",
    "completado",
    "inactivo",
    "cancelado"
]


class ProyectoSchema(Schema):
    """
    Schema Marshmallow para validación y serialización de la entidad Proyecto.
    """
    id_proyecto = fields.Int(dump_only=True)
    id_usuario = fields.Int(allow_none=True)
    id_cliente = fields.Int(required=False, allow_none=True)
    nombre = fields.Str(
        required=True,
        validate=[
            validate.Length(min=2, max=150, error="El nombre debe tener entre 2 y 150 caracteres.")
        ]
    )
    descripcion = fields.Str(allow_none=True, validate=validate.Length(max=500))
    cliente = fields.Str(allow_none=True)
    ubicacion = fields.Str(allow_none=True, validate=validate.Length(max=255))
    area_m2 = fields.Decimal(as_string=False, places=2, allow_none=True)
    estado = fields.Str(
        validate=validate.OneOf(
            ESTADOS_PROYECTO_PERMITIDOS,
            error=f"Estado inválido. Opciones permitidas: {', '.join(ESTADOS_PROYECTO_PERMITIDOS)}"
        ),
        load_default="activo"
    )
    total_presupuestos = fields.Int(dump_only=True)
    fecha_creacion = fields.DateTime(dump_only=True)
    cliente_relacion = fields.Nested(ClienteSchema, dump_only=True)

    @validates("nombre")
    def validar_nombre_no_vacio(self, valor):
        if not valor or not valor.strip():
            raise ValidationError("El nombre del proyecto no puede estar vacío ni contener solo espacios.")

    @validates("area_m2")
    def validar_area_positiva(self, valor):
        if valor is not None and valor < 0:
            raise ValidationError("El área de trabajo en m² no puede ser negativa.")
