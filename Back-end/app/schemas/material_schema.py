from marshmallow import Schema, fields, validate, validates, ValidationError


class MaterialSchema(Schema):
    """
    Schema Marshmallow para validación y serialización de la entidad Material.
    """
    id_material = fields.Int(dump_only=True)
    nombre = fields.Str(
        required=True,
        validate=[
            validate.Length(min=2, max=150, error="El nombre del material debe tener entre 2 y 150 caracteres.")
        ]
    )
    descripcion = fields.Str(allow_none=True, validate=validate.Length(max=500))
    unidad_medida = fields.Str(
        required=True,
        validate=[
            validate.Length(min=1, max=50, error="La unidad de medida es obligatoria (máx 50 caracteres).")
        ]
    )
    precio_material = fields.Decimal(
        required=True,
        as_string=True,
        places=2,
        error_messages={"invalid": "El precio del material debe ser un valor decimal válido."}
    )
    estado = fields.Bool(load_default=True)
    fecha_creacion = fields.DateTime(dump_only=True)

    @validates("nombre")
    def validar_nombre_no_vacio(self, valor):
        if not valor or not valor.strip():
            raise ValidationError("El nombre del material no puede estar vacío.")

    @validates("precio_material")
    def validar_precio_no_negativo(self, valor):
        if valor is not None and valor < 0:
            raise ValidationError("El precio del material no puede ser negativo.")
