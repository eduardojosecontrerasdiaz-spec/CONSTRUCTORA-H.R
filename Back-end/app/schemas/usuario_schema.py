from marshmallow import Schema, fields, validate


class UsuarioSchema(Schema):
    """
    Schema Marshmallow para validación y serialización de la entidad Usuario.
    """
    id_usuario = fields.Int(dump_only=True)
    id_rol = fields.Int(required=True)
    nombre = fields.Str(
        required=True,
        validate=[validate.Length(min=2, max=100, error="El nombre debe tener entre 2 y 100 caracteres.")]
    )
    apellido = fields.Str(
        required=True,
        validate=[validate.Length(min=2, max=100, error="El apellido debe tener entre 2 y 100 caracteres.")]
    )
    correo = fields.Email(required=True, error_messages={"invalid": "Formato de correo electrónico inválido."})
    estado = fields.Bool(load_default=True)
    fecha_creacion = fields.DateTime(dump_only=True)
    rol = fields.Function(lambda obj: obj.rol.nombre if obj.rol else None, dump_only=True)
