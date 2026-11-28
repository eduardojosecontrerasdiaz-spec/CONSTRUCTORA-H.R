CREATE DATABASE IF NOT EXISTS constructora_hr_db
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;

USE constructora_hr_db;

CREATE TABLE IF NOT EXISTS rol (
    id_rol INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(50) NOT NULL UNIQUE,
    descripcion VARCHAR(255) NULL,
    estado BOOLEAN NOT NULL,
    fecha_creacion DATETIME NOT NULL
);

CREATE TABLE IF NOT EXISTS permiso (
    id_permiso INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL UNIQUE,
    descripcion VARCHAR(255) NULL,
    estado BOOLEAN NOT NULL,
    fecha_creacion DATETIME NOT NULL
);

CREATE TABLE IF NOT EXISTS rol_permiso (
    id_rol INT NOT NULL,
    id_permiso INT NOT NULL,
    PRIMARY KEY (id_rol, id_permiso),
    FOREIGN KEY (id_rol) REFERENCES rol(id_rol),
    FOREIGN KEY (id_permiso) REFERENCES permiso(id_permiso)
);

CREATE TABLE IF NOT EXISTS usuario (
    id_usuario INT AUTO_INCREMENT PRIMARY KEY,
    id_rol INT NOT NULL,
    nombre VARCHAR(100) NOT NULL,
    apellido VARCHAR(100) NOT NULL,
    correo VARCHAR(150) NOT NULL UNIQUE,
    contrasena VARCHAR(255) NOT NULL,
    estado BOOLEAN NOT NULL,
    fecha_creacion DATETIME NOT NULL,
    FOREIGN KEY (id_rol) REFERENCES rol(id_rol)
);

CREATE TABLE IF NOT EXISTS codigo_recuperacion (
    id_codigo INT AUTO_INCREMENT PRIMARY KEY,
    id_usuario INT NOT NULL,
    codigo VARCHAR(255) NOT NULL,
    intentos_fallidos INT NOT NULL DEFAULT 0,
    fecha_creacion DATETIME NOT NULL,
    fecha_expiracion DATETIME NOT NULL,
    utilizado BOOLEAN NOT NULL,
    FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario)
);

CREATE TABLE IF NOT EXISTS cliente (
    id_cliente INT AUTO_INCREMENT PRIMARY KEY,
    id_usuario INT NULL,
    nombre VARCHAR(150) NOT NULL,
    tipo_cliente VARCHAR(50) NOT NULL DEFAULT 'persona',
    tipo_documento VARCHAR(20) NOT NULL DEFAULT 'CC',
    numero_documento VARCHAR(50) NOT NULL UNIQUE,
    telefono VARCHAR(50) NULL,
    correo VARCHAR(150) NULL,
    direccion VARCHAR(255) NULL,
    ciudad VARCHAR(100) NULL,
    estado VARCHAR(50) NOT NULL DEFAULT 'activo',
    notas VARCHAR(500) NULL,
    fecha_creacion DATETIME NOT NULL,
    FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario)
);

CREATE TABLE IF NOT EXISTS proyecto (
    id_proyecto INT AUTO_INCREMENT PRIMARY KEY,
    id_usuario INT NOT NULL,
    id_cliente INT NULL,
    nombre VARCHAR(150) NOT NULL,
    descripcion VARCHAR(500) NULL,
    cliente VARCHAR(150) NULL,
    ubicacion VARCHAR(255) NULL,
    area_m2 DECIMAL(10, 2) NULL DEFAULT 0.0,
    estado VARCHAR(50) NOT NULL DEFAULT 'activo',
    fecha_creacion DATETIME NOT NULL,
    FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario),
    FOREIGN KEY (id_cliente) REFERENCES cliente(id_cliente)
);

CREATE TABLE IF NOT EXISTS material (
    id_material INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(150) NOT NULL UNIQUE,
    descripcion VARCHAR(500) NULL,
    unidad_medida VARCHAR(50) NOT NULL,
    precio_material DECIMAL(12, 2) NOT NULL,
    estado BOOLEAN NOT NULL,
    fecha_creacion DATETIME NOT NULL
);

CREATE TABLE IF NOT EXISTS material_proveedor (
    id_material_proveedor INT AUTO_INCREMENT PRIMARY KEY,
    id_material INT NOT NULL,
    proveedor VARCHAR(100) NOT NULL,
    sku VARCHAR(150) NOT NULL,
    referencia VARCHAR(150) NULL,
    termino_busqueda VARCHAR(255) NOT NULL,
    nombre_producto VARCHAR(255) NOT NULL,
    marca VARCHAR(150) NULL,
    enlace VARCHAR(500) NULL,
    unidad_proveedor VARCHAR(50) NULL,
    multiplicador_proveedor DECIMAL(12, 4) NULL,
    factor_conversion DECIMAL(12, 4) NULL,
    activo BOOLEAN NOT NULL DEFAULT 1,
    fecha_creacion DATETIME NOT NULL,
    CONSTRAINT uq_proveedor_sku UNIQUE (proveedor, sku),
    CONSTRAINT chk_mat_prov_multiplicador_positivo CHECK (multiplicador_proveedor IS NULL OR multiplicador_proveedor > 0),
    CONSTRAINT chk_mat_prov_factor_positivo CHECK (factor_conversion IS NULL OR factor_conversion > 0),
    FOREIGN KEY (id_material) REFERENCES material(id_material)
) ENGINE=InnoDB CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS historial_precio_material (
    id_historial INT AUTO_INCREMENT PRIMARY KEY,
    id_material_proveedor INT NOT NULL,
    precio DECIMAL(14, 2) NOT NULL,
    precio_lista DECIMAL(14, 2) NULL,
    disponibilidad INT NULL,
    vendedor VARCHAR(150) NULL,
    seller_id VARCHAR(100) NULL,
    seller_default BOOLEAN NULL,
    precio_por_unidad_material DECIMAL(14, 2) NULL,
    fecha_consulta DATETIME NOT NULL,
    enlace VARCHAR(500) NULL,
    CONSTRAINT chk_hist_precio_positivo CHECK (precio > 0),
    CONSTRAINT chk_hist_precio_lista_positivo CHECK (precio_lista IS NULL OR precio_lista > 0),
    CONSTRAINT chk_hist_disponibilidad_no_negativa CHECK (disponibilidad IS NULL OR disponibilidad >= 0),
    CONSTRAINT chk_hist_precio_unidad_positivo CHECK (precio_por_unidad_material IS NULL OR precio_por_unidad_material > 0),
    FOREIGN KEY (id_material_proveedor) REFERENCES material_proveedor(id_material_proveedor)
) ENGINE=InnoDB CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS presupuesto (
    id_presupuesto INT AUTO_INCREMENT PRIMARY KEY,
    id_proyecto INT NOT NULL,
    fecha DATETIME NOT NULL,
    monto_total DECIMAL(14, 2) NOT NULL,
    categoria VARCHAR(100) NOT NULL,
    estado VARCHAR(50) NOT NULL,
    motivo_rechazo VARCHAR(500) NULL,
    FOREIGN KEY (id_proyecto) REFERENCES proyecto(id_proyecto)
);

CREATE TABLE IF NOT EXISTS detalle_presupuesto (
    id_detalle INT AUTO_INCREMENT PRIMARY KEY,
    id_presupuesto INT NOT NULL,
    id_material INT NOT NULL,
    cantidad DECIMAL(12, 2) NOT NULL,
    precio_unitario DECIMAL(14, 2) NOT NULL,
    subtotal DECIMAL(14, 2) NOT NULL,
    FOREIGN KEY (id_presupuesto) REFERENCES presupuesto(id_presupuesto),
    FOREIGN KEY (id_material) REFERENCES material(id_material)
);

CREATE TABLE IF NOT EXISTS version_presupuesto (
    id_version INT AUTO_INCREMENT PRIMARY KEY,
    id_presupuesto INT NOT NULL,
    numero_version INT NOT NULL,
    monto_total DECIMAL(14, 2) NOT NULL,
    fecha_creacion DATETIME NOT NULL,
    motivo VARCHAR(500) NULL,
    estado VARCHAR(50) NOT NULL,
    FOREIGN KEY (id_presupuesto) REFERENCES presupuesto(id_presupuesto)
);

CREATE TABLE IF NOT EXISTS detalle_version_presupuesto (
    id_detalle_version INT AUTO_INCREMENT PRIMARY KEY,
    id_version INT NOT NULL,
    id_material INT NOT NULL,
    cantidad DECIMAL(12, 2) NOT NULL,
    precio_unitario DECIMAL(14, 2) NOT NULL,
    subtotal DECIMAL(14, 2) NOT NULL,
    FOREIGN KEY (id_version) REFERENCES version_presupuesto(id_version),
    FOREIGN KEY (id_material) REFERENCES material(id_material)
);

CREATE TABLE IF NOT EXISTS plantilla (
    id_plantilla INT AUTO_INCREMENT PRIMARY KEY,
    id_usuario INT NOT NULL,
    nombre VARCHAR(150) NOT NULL UNIQUE,
    descripcion VARCHAR(500) NULL,
    estado BOOLEAN NOT NULL,
    fecha_creacion DATETIME NOT NULL,
    FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario)
);

CREATE TABLE IF NOT EXISTS detalle_plantilla (
    id_detalle_plantilla INT AUTO_INCREMENT PRIMARY KEY,
    id_plantilla INT NOT NULL,
    id_material INT NOT NULL,
    cantidad DECIMAL(12, 2) NOT NULL,
    precio_unitario DECIMAL(14, 2) NOT NULL,
    subtotal DECIMAL(14, 2) NOT NULL,
    FOREIGN KEY (id_plantilla) REFERENCES plantilla(id_plantilla),
    FOREIGN KEY (id_material) REFERENCES material(id_material)
);

CREATE TABLE IF NOT EXISTS ingreso (
    id_ingreso INT AUTO_INCREMENT PRIMARY KEY,
    id_proyecto INT NOT NULL,
    concepto VARCHAR(255) NOT NULL,
    monto DECIMAL(14, 2) NOT NULL,
    fecha DATETIME NOT NULL,
    estado BOOLEAN NOT NULL,
    FOREIGN KEY (id_proyecto) REFERENCES proyecto(id_proyecto)
);

CREATE TABLE IF NOT EXISTS egreso (
    id_egreso INT AUTO_INCREMENT PRIMARY KEY,
    id_proyecto INT NOT NULL,
    concepto VARCHAR(255) NOT NULL,
    monto DECIMAL(14, 2) NOT NULL,
    fecha DATETIME NOT NULL,
    estado BOOLEAN NOT NULL,
    FOREIGN KEY (id_proyecto) REFERENCES proyecto(id_proyecto)
);

CREATE TABLE IF NOT EXISTS notificacion (
    id_notificacion INT AUTO_INCREMENT PRIMARY KEY,
    id_usuario INT NOT NULL,
    tipo VARCHAR(50) NOT NULL,
    mensaje VARCHAR(500) NOT NULL,
    canal VARCHAR(50) NOT NULL,
    estado BOOLEAN NOT NULL,
    fecha_creacion DATETIME NOT NULL,
    FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario)
);

CREATE TABLE IF NOT EXISTS auditoria (
    id_auditoria INT AUTO_INCREMENT PRIMARY KEY,
    id_usuario INT NOT NULL,
    accion VARCHAR(100) NOT NULL,
    entidad VARCHAR(100) NOT NULL,
    id_entidad INT NULL,
    descripcion VARCHAR(500) NULL,
    fecha DATETIME NOT NULL,
    FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario)
);