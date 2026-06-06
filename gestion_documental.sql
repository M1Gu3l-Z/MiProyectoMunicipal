-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Servidor: 127.0.0.1
-- Tiempo de generación: 06-06-2026 a las 07:09:56
-- Versión del servidor: 10.4.32-MariaDB
-- Versión de PHP: 8.2.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Base de datos: `gestion_documental`
--

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `areas_municipales`
--

CREATE TABLE `areas_municipales` (
  `id` int(11) NOT NULL,
  `nombre` varchar(100) NOT NULL,
  `descripcion` varchar(255) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `areas_municipales`
--

INSERT INTO `areas_municipales` (`id`, `nombre`, `descripcion`) VALUES
(1, 'Comercializacion', 'Licencias de funcionamiento y autorizaciones comerciales'),
(2, 'Defensa Civil', 'Inspecciones técnicas de seguridad y emergencias'),
(3, 'Desarrollo Urbano', 'Habilitaciones urbanas y constancias de posesión'),
(4, 'Fiscalizacion', 'Denuncias y fiscalización de establecimientos'),
(5, 'Medio Ambiente', 'Gestión ambiental, áreas verdes y limpieza'),
(6, 'Obras Publicas', 'Infraestructura, pistas, desagüe y obras'),
(7, 'Registro Civil', 'Partidas de nacimiento, matrimonio y rectificaciones'),
(8, 'Rentas', 'Arbitrios, impuesto predial y exoneraciones'),
(9, 'Salud', 'Carnets de sanidad y salubridad pública');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `auditoria`
--

CREATE TABLE `auditoria` (
  `id` int(11) NOT NULL,
  `usuario_id` int(11) DEFAULT NULL,
  `accion` varchar(50) NOT NULL,
  `tabla_afectada` varchar(50) NOT NULL,
  `registro_id` varchar(50) DEFAULT NULL,
  `valor_anterior` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL CHECK (json_valid(`valor_anterior`)),
  `valor_nuevo` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL CHECK (json_valid(`valor_nuevo`)),
  `direccion_ip` varchar(45) DEFAULT NULL,
  `fecha` datetime NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `auditoria`
--

INSERT INTO `auditoria` (`id`, `usuario_id`, `accion`, `tabla_afectada`, `registro_id`, `valor_anterior`, `valor_nuevo`, `direccion_ip`, `fecha`) VALUES
(1, 1, 'INICIO_SESION', 'usuarios', '1', NULL, NULL, '127.0.0.1', '2026-06-05 23:34:02'),
(2, 1, 'INICIO_SESION', 'usuarios', '1', NULL, NULL, '127.0.0.1', '2026-06-05 23:34:18'),
(3, 4, 'INICIO_SESION', 'usuarios', '4', NULL, NULL, '127.0.0.1', '2026-06-05 23:54:37'),
(4, 4, 'INICIO_SESION', 'usuarios', '4', NULL, NULL, '127.0.0.1', '2026-06-05 23:55:10'),
(5, 4, 'SUBIR_CURRICULUM', 'curriculums', '1', NULL, '{\"nombre\": \"LUIS miguel\", \"archivo\": \"a11893a0bc1d4ff285dcd73f4aa5e8cb_CV 25-De la cruz Santos.pdf\", \"puntaje\": 20}', '127.0.0.1', '2026-06-05 23:56:51'),
(6, 4, 'CREAR_TRAMITE', 'tramites', '2e57f2cd', NULL, '{\"texto\": \"trabajo\", \"area\": \"Obras Publicas\", \"prioridad\": \"Media\"}', '127.0.0.1', '2026-06-05 23:57:41'),
(7, 4, 'CIERRE_SESION', 'usuarios', '4', NULL, NULL, '127.0.0.1', '2026-06-06 00:03:48'),
(8, 1, 'INICIO_SESION', 'usuarios', '1', NULL, NULL, '127.0.0.1', '2026-06-06 00:04:50');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `curriculums`
--

CREATE TABLE `curriculums` (
  `id` int(11) NOT NULL,
  `postulante_id` int(11) NOT NULL,
  `nombre_archivo` varchar(255) NOT NULL,
  `contenido_texto` longtext DEFAULT NULL,
  `experiencia_anos` decimal(4,1) DEFAULT 0.0,
  `estudios` text DEFAULT NULL,
  `certificaciones` text DEFAULT NULL,
  `habilidades` text DEFAULT NULL,
  `fecha_carga` datetime NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `curriculums`
--

INSERT INTO `curriculums` (`id`, `postulante_id`, `nombre_archivo`, `contenido_texto`, `experiencia_anos`, `estudios`, `certificaciones`, `habilidades`, `fecha_carga`) VALUES
(1, 1, 'a11893a0bc1d4ff285dcd73f4aa5e8cb_CV 25-De la cruz Santos.pdf', 'Información de Contacto \n\n912158771 \n\nluisdelacruz0530@gmail.com \n\nLUIS MIGUEL DE LA CRUZ SANTOS \n\nAnalista Programador Software \n\nResumen Profesional \n\nProfesional con capacidad de aprendizaje, adaptabilidad y compromiso, \n\nenfocado en potenciar la eficiencia y modernización de proyectos \n\ntecnológicos. Cuento con una sólida base en análisis y desarrollo de \n\nsoftware, y busco aplicar mis conocimientos en Java, Python, SQL y otras \n\ntecnologías para contribuir al desarrollo de proyectos innovadores, \n\nmientras continúo aprendiendo y creciendo en un entorno profesional \n\ndinámico. \n\n▪\n\nLenguajes de Programación: Java, Python, C++, \nJavaScript, HTML, CSS, PHP, SQL. \n▪\nBases de Datos: MySQL, SQL Server, Oracle. \n▪ Herramientas de Diagramado: Microsoft Visio, \n\nLucidchart, draw.io, StarUML. \nSoftware de Redes: Cisco Packet Tracer. \n\n▪\n\n Certificaciones \n\n• Get Connected (Cisco Networking Academy) \n\n•\n\n•\n\n•\n\nIntroduction to IoT (Cisco Networking Academy) \n\nRed Hat System Administration I (RH124) \n\nJava Fundamentals \n\n \n  \n  \n \n  \n  \n  \n \n  \n  \n  \n  \n  \n  \n \n  \n  \n  \n \n \n \n   \n \nAnexos: Certificados \n\n \n \n \n \n \nInformación de Contacto', 0.0, 'de Contacto \n\n912158771 \n\nluisdelacruz0530@gmail', '[]', '[\"proyectos\", \"redes\", \"desarrollo\", \"profesional\"]', '2026-06-05 23:56:51');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `historial_tramites`
--

CREATE TABLE `historial_tramites` (
  `id` int(11) NOT NULL,
  `tramite_id` varchar(8) NOT NULL,
  `estado` varchar(50) NOT NULL,
  `nota` text DEFAULT NULL,
  `usuario_id` int(11) DEFAULT NULL,
  `fecha` datetime NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `historial_tramites`
--

INSERT INTO `historial_tramites` (`id`, `tramite_id`, `estado`, `nota`, `usuario_id`, `fecha`) VALUES
(1, '2e57f2cd', 'Recibido', 'Tramite registrado en el sistema', 4, '2026-06-05 23:57:41');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `notificaciones`
--

CREATE TABLE `notificaciones` (
  `id` int(11) NOT NULL,
  `tramite_id` varchar(8) NOT NULL,
  `mensaje` text NOT NULL,
  `leida` tinyint(1) NOT NULL DEFAULT 0,
  `fecha` datetime NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `notificaciones`
--

INSERT INTO `notificaciones` (`id`, `tramite_id`, `mensaje`, `leida`, `fecha`) VALUES
(1, '2e57f2cd', 'Su tramite ha sido recibido y asignado a Obras Publicas con prioridad Media.', 1, '2026-06-05 23:57:41');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `postulantes`
--

CREATE TABLE `postulantes` (
  `id` int(11) NOT NULL,
  `nombre` varchar(200) NOT NULL,
  `email` varchar(150) NOT NULL,
  `telefono` varchar(15) DEFAULT NULL,
  `dni` varchar(8) DEFAULT NULL,
  `direccion` varchar(255) DEFAULT NULL,
  `puesto_postula` varchar(150) NOT NULL,
  `estado` enum('Apto','En evaluacion','No apto','Preseleccionado','Entrevistado','Contratado','Descartado') NOT NULL DEFAULT 'En evaluacion',
  `puntaje_total` int(11) DEFAULT 0,
  `confianza` decimal(5,2) DEFAULT 0.00,
  `fecha_postulacion` datetime NOT NULL DEFAULT current_timestamp(),
  `fecha_actualizacion` datetime NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `postulantes`
--

INSERT INTO `postulantes` (`id`, `nombre`, `email`, `telefono`, `dni`, `direccion`, `puesto_postula`, `estado`, `puntaje_total`, `confianza`, `fecha_postulacion`, `fecha_actualizacion`) VALUES
(1, 'LUIS miguel', 'luisdelacruz0530@gmail.com', '912158771', '71594211', NULL, 'tecnico superios de sistemas', 'No apto', 20, 17.00, '2026-06-05 23:56:51', '2026-06-05 23:56:51');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `resultados_ml`
--

CREATE TABLE `resultados_ml` (
  `id` int(11) NOT NULL,
  `curriculum_id` int(11) DEFAULT NULL,
  `tramite_id` varchar(8) DEFAULT NULL,
  `tipo_prediccion` enum('curriculum','tramite_area','tramite_prioridad') NOT NULL,
  `etiqueta_predicha` varchar(100) NOT NULL,
  `confianza` decimal(5,2) NOT NULL,
  `detalle_json` longtext CHARACTER SET utf8mb4 COLLATE utf8mb4_bin DEFAULT NULL CHECK (json_valid(`detalle_json`)),
  `fecha_prediccion` datetime NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `resultados_ml`
--

INSERT INTO `resultados_ml` (`id`, `curriculum_id`, `tramite_id`, `tipo_prediccion`, `etiqueta_predicha`, `confianza`, `detalle_json`, `fecha_prediccion`) VALUES
(1, 1, NULL, 'curriculum', 'No apto', 17.00, '{\"puntaje_total\": 20, \"puntaje_experiencia\": 40, \"puntaje_formacion\": 20, \"similitud_textual\": 0.0}', '2026-06-05 23:56:51'),
(2, NULL, '2e57f2cd', 'tramite_area', 'Obras Publicas', 13.56, NULL, '2026-06-05 23:57:41');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `tramites`
--

CREATE TABLE `tramites` (
  `id` varchar(8) NOT NULL,
  `texto` text NOT NULL,
  `solicitante` varchar(200) NOT NULL DEFAULT 'Anónimo',
  `dni` varchar(8) DEFAULT NULL,
  `direccion` varchar(255) DEFAULT NULL,
  `area` varchar(100) NOT NULL,
  `prioridad` enum('Alta','Media','Baja') NOT NULL DEFAULT 'Media',
  `estado` enum('Recibido','En Proceso','Derivado','Observado','Completado','Archivado') NOT NULL DEFAULT 'Recibido',
  `usuario_creo` int(11) DEFAULT NULL,
  `usuario_modifico` int(11) DEFAULT NULL,
  `fecha_creacion` datetime NOT NULL DEFAULT current_timestamp(),
  `fecha_actualizacion` datetime NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `tramites`
--

INSERT INTO `tramites` (`id`, `texto`, `solicitante`, `dni`, `direccion`, `area`, `prioridad`, `estado`, `usuario_creo`, `usuario_modifico`, `fecha_creacion`, `fecha_actualizacion`) VALUES
('2e57f2cd', 'trabajo', 'juan perez', '71594211', 'lima123', 'Obras Publicas', 'Media', 'Recibido', 4, 4, '2026-06-05 23:57:41', '2026-06-05 23:57:41');

-- --------------------------------------------------------

--
-- Estructura de tabla para la tabla `usuarios`
--

CREATE TABLE `usuarios` (
  `id` int(11) NOT NULL,
  `nombre` varchar(150) NOT NULL,
  `email` varchar(150) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `rol` enum('Administrador','Recepcionista','Jefe Area','Ciudadano') NOT NULL DEFAULT 'Ciudadano',
  `dni` varchar(8) DEFAULT NULL,
  `telefono` varchar(15) DEFAULT NULL,
  `activo` tinyint(1) NOT NULL DEFAULT 1,
  `ultimo_acceso` datetime DEFAULT NULL,
  `fecha_creacion` datetime NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para la tabla `usuarios`
--

INSERT INTO `usuarios` (`id`, `nombre`, `email`, `password_hash`, `rol`, `dni`, `telefono`, `activo`, `ultimo_acceso`, `fecha_creacion`) VALUES
(1, 'Administrador Municipal', 'admin@muniyau.gob.pe', '$2b$12$MzWQYkg4lAh.85AW/.YSmeOxOOOqEW6D8ttVVYrAbuWTq68GGqNRa', 'Administrador', '12345678', NULL, 1, '2026-06-06 00:04:50', '2026-06-05 23:32:50'),
(2, 'Recepcionista Central', 'recepcion@muniyau.gob.pe', '$2b$12$MzWQYkg4lAh.85AW/.YSmeOxOOOqEW6D8ttVVYrAbuWTq68GGqNRa', 'Recepcionista', '87654321', NULL, 1, NULL, '2026-06-05 23:32:50'),
(3, 'Jefe de Obras Publicas', 'jefatura@muniyau.gob.pe', '$2b$12$MzWQYkg4lAh.85AW/.YSmeOxOOOqEW6D8ttVVYrAbuWTq68GGqNRa', 'Jefe Area', '45678912', NULL, 1, NULL, '2026-06-05 23:32:50'),
(4, 'Ciudadano Ejemplo', 'ciudadano@mail.com', '$2b$12$MzWQYkg4lAh.85AW/.YSmeOxOOOqEW6D8ttVVYrAbuWTq68GGqNRa', 'Ciudadano', '98765432', NULL, 1, '2026-06-05 23:55:10', '2026-06-05 23:32:50');

--
-- Índices para tablas volcadas
--

--
-- Indices de la tabla `areas_municipales`
--
ALTER TABLE `areas_municipales`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `nombre` (`nombre`);

--
-- Indices de la tabla `auditoria`
--
ALTER TABLE `auditoria`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_usuario` (`usuario_id`),
  ADD KEY `idx_tabla` (`tabla_afectada`),
  ADD KEY `idx_fecha` (`fecha`);

--
-- Indices de la tabla `curriculums`
--
ALTER TABLE `curriculums`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_postulante` (`postulante_id`);

--
-- Indices de la tabla `historial_tramites`
--
ALTER TABLE `historial_tramites`
  ADD PRIMARY KEY (`id`),
  ADD KEY `usuario_id` (`usuario_id`),
  ADD KEY `idx_tramite` (`tramite_id`);

--
-- Indices de la tabla `notificaciones`
--
ALTER TABLE `notificaciones`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_tramite` (`tramite_id`),
  ADD KEY `idx_leida` (`leida`);

--
-- Indices de la tabla `postulantes`
--
ALTER TABLE `postulantes`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `dni` (`dni`),
  ADD KEY `idx_estado` (`estado`),
  ADD KEY `idx_puesto` (`puesto_postula`);

--
-- Indices de la tabla `resultados_ml`
--
ALTER TABLE `resultados_ml`
  ADD PRIMARY KEY (`id`),
  ADD KEY `curriculum_id` (`curriculum_id`),
  ADD KEY `tramite_id` (`tramite_id`),
  ADD KEY `idx_tipo` (`tipo_prediccion`);

--
-- Indices de la tabla `tramites`
--
ALTER TABLE `tramites`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_area` (`area`),
  ADD KEY `idx_prioridad` (`prioridad`),
  ADD KEY `idx_estado` (`estado`),
  ADD KEY `idx_fecha` (`fecha_creacion`),
  ADD KEY `idx_usuario_creo` (`usuario_creo`),
  ADD KEY `usuario_modifico` (`usuario_modifico`);

--
-- Indices de la tabla `usuarios`
--
ALTER TABLE `usuarios`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `email` (`email`),
  ADD KEY `idx_rol` (`rol`),
  ADD KEY `idx_email` (`email`);

--
-- AUTO_INCREMENT de las tablas volcadas
--

--
-- AUTO_INCREMENT de la tabla `areas_municipales`
--
ALTER TABLE `areas_municipales`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=10;

--
-- AUTO_INCREMENT de la tabla `auditoria`
--
ALTER TABLE `auditoria`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=9;

--
-- AUTO_INCREMENT de la tabla `curriculums`
--
ALTER TABLE `curriculums`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT de la tabla `historial_tramites`
--
ALTER TABLE `historial_tramites`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT de la tabla `notificaciones`
--
ALTER TABLE `notificaciones`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT de la tabla `postulantes`
--
ALTER TABLE `postulantes`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=2;

--
-- AUTO_INCREMENT de la tabla `resultados_ml`
--
ALTER TABLE `resultados_ml`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT de la tabla `usuarios`
--
ALTER TABLE `usuarios`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=5;

--
-- Restricciones para tablas volcadas
--

--
-- Filtros para la tabla `auditoria`
--
ALTER TABLE `auditoria`
  ADD CONSTRAINT `auditoria_ibfk_1` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios` (`id`) ON DELETE SET NULL;

--
-- Filtros para la tabla `curriculums`
--
ALTER TABLE `curriculums`
  ADD CONSTRAINT `curriculums_ibfk_1` FOREIGN KEY (`postulante_id`) REFERENCES `postulantes` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `historial_tramites`
--
ALTER TABLE `historial_tramites`
  ADD CONSTRAINT `historial_tramites_ibfk_1` FOREIGN KEY (`tramite_id`) REFERENCES `tramites` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `historial_tramites_ibfk_2` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios` (`id`) ON DELETE SET NULL;

--
-- Filtros para la tabla `notificaciones`
--
ALTER TABLE `notificaciones`
  ADD CONSTRAINT `notificaciones_ibfk_1` FOREIGN KEY (`tramite_id`) REFERENCES `tramites` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `resultados_ml`
--
ALTER TABLE `resultados_ml`
  ADD CONSTRAINT `resultados_ml_ibfk_1` FOREIGN KEY (`curriculum_id`) REFERENCES `curriculums` (`id`) ON DELETE CASCADE,
  ADD CONSTRAINT `resultados_ml_ibfk_2` FOREIGN KEY (`tramite_id`) REFERENCES `tramites` (`id`) ON DELETE CASCADE;

--
-- Filtros para la tabla `tramites`
--
ALTER TABLE `tramites`
  ADD CONSTRAINT `tramites_ibfk_1` FOREIGN KEY (`usuario_creo`) REFERENCES `usuarios` (`id`) ON DELETE SET NULL,
  ADD CONSTRAINT `tramites_ibfk_2` FOREIGN KEY (`usuario_modifico`) REFERENCES `usuarios` (`id`) ON DELETE SET NULL;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
