-- ============================================================
-- SCRIPT SQL: Sistema Inteligente de Gestión Documental
-- y Selección de Currículos para Municipalidad
-- Base de datos: gestion_documental
-- ============================================================

CREATE DATABASE IF NOT EXISTS gestion_documental
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE gestion_documental;

-- ============================================================
-- TABLA: areas_municipales
-- ============================================================
CREATE TABLE IF NOT EXISTS areas_municipales (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL UNIQUE,
    descripcion VARCHAR(255) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

INSERT INTO areas_municipales (nombre, descripcion) VALUES
('Comercializacion', 'Licencias de funcionamiento y autorizaciones comerciales'),
('Defensa Civil', 'Inspecciones técnicas de seguridad y emergencias'),
('Desarrollo Urbano', 'Habilitaciones urbanas y constancias de posesión'),
('Fiscalizacion', 'Denuncias y fiscalización de establecimientos'),
('Medio Ambiente', 'Gestión ambiental, áreas verdes y limpieza'),
('Obras Publicas', 'Infraestructura, pistas, desagüe y obras'),
('Registro Civil', 'Partidas de nacimiento, matrimonio y rectificaciones'),
('Rentas', 'Arbitrios, impuesto predial y exoneraciones'),
('Salud', 'Carnets de sanidad y salubridad pública');

-- ============================================================
-- TABLA: usuarios (login con roles)
-- ============================================================
CREATE TABLE IF NOT EXISTS usuarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(150) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    rol ENUM('Administrador','Recepcionista','Jefe Area','Ciudadano') NOT NULL DEFAULT 'Ciudadano',
    dni VARCHAR(8) DEFAULT NULL,
    telefono VARCHAR(15) DEFAULT NULL,
    activo TINYINT(1) NOT NULL DEFAULT 1,
    ultimo_acceso DATETIME DEFAULT NULL,
    fecha_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_rol (rol),
    INDEX idx_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Contraseña por defecto: admin123 (bcrypt hash generado)
INSERT INTO usuarios (nombre, email, password_hash, rol, dni) VALUES
('Administrador Municipal', 'admin@muniyau.gob.pe', '$2b$12$kiqoTbsVfKGEQ9MIv1S1ZeAsl8MEnqzKNI/ZD6MRpFhIynpYncB5y', 'Administrador', '12345678'),
('Recepcionista Central', 'recepcion@muniyau.gob.pe', '$2b$12$kiqoTbsVfKGEQ9MIv1S1ZeAsl8MEnqzKNI/ZD6MRpFhIynpYncB5y', 'Recepcionista', '87654321'),
('Jefe de Obras Publicas', 'jefatura@muniyau.gob.pe', '$2b$12$kiqoTbsVfKGEQ9MIv1S1ZeAsl8MEnqzKNI/ZD6MRpFhIynpYncB5y', 'Jefe Area', '45678912'),
('Ciudadano Ejemplo', 'ciudadano@mail.com', '$2b$12$kiqoTbsVfKGEQ9MIv1S1ZeAsl8MEnqzKNI/ZD6MRpFhIynpYncB5y', 'Ciudadano', '98765432');

-- ============================================================
-- TABLA: tramites
-- ============================================================
CREATE TABLE IF NOT EXISTS tramites (
    id VARCHAR(8) PRIMARY KEY,
    texto TEXT NOT NULL,
    solicitante VARCHAR(200) NOT NULL DEFAULT 'Anónimo',
    dni VARCHAR(8) DEFAULT NULL,
    direccion VARCHAR(255) DEFAULT NULL,
    area VARCHAR(100) NOT NULL,
    prioridad ENUM('Alta','Media','Baja') NOT NULL DEFAULT 'Media',
    estado ENUM('Recibido','En Proceso','Derivado','Observado','Completado','Archivado') NOT NULL DEFAULT 'Recibido',
    usuario_creo INT DEFAULT NULL,
    usuario_modifico INT DEFAULT NULL,
    fecha_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_area (area),
    INDEX idx_prioridad (prioridad),
    INDEX idx_estado (estado),
    INDEX idx_fecha (fecha_creacion),
    INDEX idx_usuario_creo (usuario_creo),
    FOREIGN KEY (usuario_creo) REFERENCES usuarios(id) ON DELETE SET NULL,
    FOREIGN KEY (usuario_modifico) REFERENCES usuarios(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================================
-- TABLA: historial_tramites
-- ============================================================
CREATE TABLE IF NOT EXISTS historial_tramites (
    id INT AUTO_INCREMENT PRIMARY KEY,
    tramite_id VARCHAR(8) NOT NULL,
    estado VARCHAR(50) NOT NULL,
    nota TEXT DEFAULT NULL,
    usuario_id INT DEFAULT NULL,
    fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tramite_id) REFERENCES tramites(id) ON DELETE CASCADE,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL,
    INDEX idx_tramite (tramite_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================================
-- TABLA: notificaciones
-- ============================================================
CREATE TABLE IF NOT EXISTS notificaciones (
    id INT AUTO_INCREMENT PRIMARY KEY,
    tramite_id VARCHAR(8) NOT NULL,
    mensaje TEXT NOT NULL,
    leida TINYINT(1) NOT NULL DEFAULT 0,
    fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tramite_id) REFERENCES tramites(id) ON DELETE CASCADE,
    INDEX idx_tramite (tramite_id),
    INDEX idx_leida (leida)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================================
-- TABLA: postulantes (módulo de reclutamiento)
-- ============================================================
CREATE TABLE IF NOT EXISTS postulantes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(200) NOT NULL,
    email VARCHAR(150) NOT NULL,
    telefono VARCHAR(15) DEFAULT NULL,
    dni VARCHAR(8) DEFAULT NULL UNIQUE,
    direccion VARCHAR(255) DEFAULT NULL,
    puesto_postula VARCHAR(150) NOT NULL,
    estado ENUM('Apto','En evaluacion','No apto','Preseleccionado','Entrevistado','Contratado','Descartado') NOT NULL DEFAULT 'En evaluacion',
    puntaje_total INT DEFAULT 0,
    confianza DECIMAL(5,2) DEFAULT 0.00,
    fecha_postulacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_estado (estado),
    INDEX idx_puesto (puesto_postula)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================================
-- TABLA: curriculums (archivos PDF subidos)
-- ============================================================
CREATE TABLE IF NOT EXISTS curriculums (
    id INT AUTO_INCREMENT PRIMARY KEY,
    postulante_id INT NOT NULL,
    nombre_archivo VARCHAR(255) NOT NULL,
    contenido_texto LONGTEXT,
    experiencia_anos DECIMAL(4,1) DEFAULT 0,
    estudios TEXT DEFAULT NULL,
    certificaciones TEXT DEFAULT NULL,
    habilidades TEXT DEFAULT NULL,
    fecha_carga DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (postulante_id) REFERENCES postulantes(id) ON DELETE CASCADE,
    INDEX idx_postulante (postulante_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================================
-- TABLA: resultados_ml (predicciones del modelo)
-- ============================================================
CREATE TABLE IF NOT EXISTS resultados_ml (
    id INT AUTO_INCREMENT PRIMARY KEY,
    curriculum_id INT DEFAULT NULL,
    tramite_id VARCHAR(8) DEFAULT NULL,
    tipo_prediccion ENUM('curriculum','tramite_area','tramite_prioridad') NOT NULL,
    etiqueta_predicha VARCHAR(100) NOT NULL,
    confianza DECIMAL(5,2) NOT NULL,
    detalle_json JSON DEFAULT NULL,
    fecha_prediccion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (curriculum_id) REFERENCES curriculums(id) ON DELETE CASCADE,
    FOREIGN KEY (tramite_id) REFERENCES tramites(id) ON DELETE CASCADE,
    INDEX idx_tipo (tipo_prediccion)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ============================================================
-- TABLA: auditoria (registro de cambios)
-- ============================================================
CREATE TABLE IF NOT EXISTS auditoria (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario_id INT DEFAULT NULL,
    accion VARCHAR(50) NOT NULL,
    tabla_afectada VARCHAR(50) NOT NULL,
    registro_id VARCHAR(50) DEFAULT NULL,
    valor_anterior JSON DEFAULT NULL,
    valor_nuevo JSON DEFAULT NULL,
    direccion_ip VARCHAR(45) DEFAULT NULL,
    fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL,
    INDEX idx_usuario (usuario_id),
    INDEX idx_tabla (tabla_afectada),
    INDEX idx_fecha (fecha)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
