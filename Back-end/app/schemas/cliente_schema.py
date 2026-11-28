import re
from marshmallow import Schema, fields, validate, validates, ValidationError


class ClienteSchema(Schema):
    """
    Schema Marshmallow para validación y serialización de la entidad Cliente.
    """
    id_cliente = fields.Int(dump_only=True)
    id_usuario = fields.Int(allow_none=True)
    nombre = fields.Str(
        required=True,
        validate=[
            validate.Length(min=2, max=150, error="El nombre debe tener entre 2 y 150 caracteres.")
        ]
    )
    tipo_cliente = fields.Str(
        validate=validate.OneOf(["persona", "empresa"], error="Tipo de cliente inválido (persona o empresa)."),
        load_default="persona"
    )
    tipo_documento = fields.Str(
        validate=validate.OneOf(
            ["CC", "NIT", "CE", "DNI", "PASAPORTE"],
            error="Tipo de documento no admitido (CC, NIT, CE, DNI o PASAPORTE)."
        ),
        load_default="CC"
    )
    numero_documento = fields.Str(
        required=True,
        validate=[
            validate.Length(min=3, max=50, error="El número de documento debe tener entre 3 y 50 caracteres.")
        ]
    )
    telefono = fields.Str(allow_none=True)
    correo = fields.Email(allow_none=True, error_messages={"invalid": "Formato de correo electrónico no válido."})
    direccion = fields.Str(allow_none=True, validate=validate.Length(max=255))
    ciudad = fields.Str(allow_none=True, validate=validate.Length(max=100))
    estado = fields.Str(
        validate=validate.OneOf(["activo", "inactivo"], error="El estado debe ser 'activo' o 'inactivo'."),
        load_default="activo"
    )
    notas = fields.Str(allow_none=True, validate=validate.Length(max=500))
    total_proyectos = fields.Int(dump_only=True)
    fecha_creacion = fields.DateTime(dump_only=True)

    @validates("nombre")
    def validar_nombre_sin_espacios(self, valor):
        if not valor or not valor.strip():
            raise ValidationError("El nombre no puede estar vacío ni contener solo espacios.")

    @validates("numero_documento")
    def validar_documento(self, valor):
        if not valor or not valor.strip():
            raise ValidationError("El número de documento es obligatorio.")
        val_clean = valor.strip()
        if val_clean.upper() in ("S/D", "SD", "SIN DOCUMENTO"):
            raise ValidationError("Debe proporcionar un número de documento real y válido.")
        if not re.match(r"^[A-Za-z0-9\.\-_]{3,50}$", val_clean):
            raise ValidationError("El número de documento contiene caracteres no permitidos o longitud inválida (3-50).")

    @validates("telefono")
    def validar_telefono(self, valor):
        if valor and valor.strip():
            val_clean = valor.strip()
            # Unificado con cliente_service: longitud 7 a 25 caracteres permitidos
            if not re.match(r"^[\+]?[0-9\s\-\(\)]{7,25}$", val_clean):
                raise ValidationError("El teléfono debe tener entre 7 y 25 caracteres numéricos y símbolos permitidos (+, -, ()).")
