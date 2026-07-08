-- ════════════════════════════════════════════════════════════════════════════
--  AGROLAC · Sistema MEA01
--  Script de creación de base de datos y tablas
-- ════════════════════════════════════════════════════════════════════════════

CREATE DATABASE IF NOT EXISTS agrolac
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE agrolac;

-- ── USUARIOS (login) ─────────────────────────────────────────────────────────
CREATE TABLE usuarios (
    id               INT AUTO_INCREMENT PRIMARY KEY,
    nombre_completo  VARCHAR(120)    NOT NULL,
    usuario          VARCHAR(50)     NOT NULL UNIQUE,
    password_hash    VARCHAR(255)    NOT NULL,
    rol              ENUM('administrador','inspector') NOT NULL DEFAULT 'inspector',
    activo           TINYINT(1)      NOT NULL DEFAULT 1,
    creado_en        DATETIME        DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ── PRODUCTOS ────────────────────────────────────────────────────────────────
CREATE TABLE productos (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    nombre      VARCHAR(100) NOT NULL,
    categoria   VARCHAR(50)  NOT NULL,
    activo      TINYINT(1)   NOT NULL DEFAULT 1
) ENGINE=InnoDB;

-- ── LOTES ────────────────────────────────────────────────────────────────────
CREATE TABLE lotes (
    id                INT AUTO_INCREMENT PRIMARY KEY,
    codigo_lote       VARCHAR(30)  NOT NULL UNIQUE,
    producto_id       INT          NOT NULL,
    fecha_produccion  DATE         NOT NULL,
    cantidad_kg       DECIMAL(10,2) NOT NULL,
    estado            ENUM('pendiente_control','en_proceso','conforme',
                            'no_conforme','observado','liberado')
                      NOT NULL DEFAULT 'pendiente_control',
    observaciones     TEXT,
    creado_en         DATETIME     DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_lotes_producto FOREIGN KEY (producto_id)
        REFERENCES productos(id)
) ENGINE=InnoDB;

-- ── PARÁMETROS DE CALIDAD ────────────────────────────────────────────────────
CREATE TABLE parametros_calidad (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    nombre      VARCHAR(100)  NOT NULL,
    unidad      VARCHAR(20),
    valor_min   DECIMAL(10,3),
    valor_max   DECIMAL(10,3),
    critico     TINYINT(1)    NOT NULL DEFAULT 0,
    categoria   VARCHAR(50),
    activo      TINYINT(1)    NOT NULL DEFAULT 1
) ENGINE=InnoDB;

-- ── CONTROLES DE CALIDAD ─────────────────────────────────────────────────────
CREATE TABLE controles_calidad (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    lote_id         INT          NOT NULL,
    fecha_control   DATETIME     NOT NULL,
    inspector       VARCHAR(120) NOT NULL,
    estado_control  ENUM('conforme','no_conforme') NOT NULL,
    observaciones   TEXT,
    CONSTRAINT fk_controles_lote FOREIGN KEY (lote_id)
        REFERENCES lotes(id)
) ENGINE=InnoDB;

-- ── RESULTADOS POR PARÁMETRO ─────────────────────────────────────────────────
CREATE TABLE resultados_parametros (
    id               INT AUTO_INCREMENT PRIMARY KEY,
    control_id       INT          NOT NULL,
    parametro_id     INT          NOT NULL,
    valor_obtenido   VARCHAR(50),
    conforme         TINYINT(1)   NOT NULL DEFAULT 1,
    observacion      VARCHAR(255),
    CONSTRAINT fk_resultados_control FOREIGN KEY (control_id)
        REFERENCES controles_calidad(id) ON DELETE CASCADE,
    CONSTRAINT fk_resultados_parametro FOREIGN KEY (parametro_id)
        REFERENCES parametros_calidad(id)
) ENGINE=InnoDB;

-- ── INCIDENCIAS ──────────────────────────────────────────────────────────────
CREATE TABLE incidencias (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    lote_id        INT          NOT NULL,
    tipo           VARCHAR(50)  NOT NULL,
    descripcion    TEXT         NOT NULL,
    parametro_id   INT          NULL,
    responsable    VARCHAR(120) NOT NULL,
    fecha_limite   DATE         NULL,
    estado         ENUM('abierta','en_seguimiento','cerrada') NOT NULL DEFAULT 'abierta',
    accion_tomada  TEXT         NULL,
    fecha_cierre   DATE         NULL,
    creado_en      DATETIME     DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_incidencias_lote FOREIGN KEY (lote_id)
        REFERENCES lotes(id),
    CONSTRAINT fk_incidencias_parametro FOREIGN KEY (parametro_id)
        REFERENCES parametros_calidad(id)
) ENGINE=InnoDB;

-- ── AUDITORÍAS BPM ───────────────────────────────────────────────────────────
CREATE TABLE bpm_secciones (
    id      INT AUTO_INCREMENT PRIMARY KEY,
    codigo  VARCHAR(10)  NOT NULL,
    nombre  VARCHAR(150) NOT NULL,
    orden   INT          NOT NULL DEFAULT 0
) ENGINE=InnoDB;

CREATE TABLE bpm_requisitos (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    seccion_id   INT          NOT NULL,
    numero       VARCHAR(10)  NOT NULL,
    descripcion  TEXT         NOT NULL,
    puntaje      INT          NOT NULL DEFAULT 1,
    CONSTRAINT fk_requisitos_seccion FOREIGN KEY (seccion_id)
        REFERENCES bpm_secciones(id)
) ENGINE=InnoDB;

CREATE TABLE bpm_auditorias (
    id                 INT AUTO_INCREMENT PRIMARY KEY,
    codigo             VARCHAR(30)  NOT NULL UNIQUE,
    responsable        VARCHAR(120) NOT NULL,
    telefono           VARCHAR(30),
    email              VARCHAR(120),
    motivo             VARCHAR(255),
    fecha_auditoria    DATE         NOT NULL,
    auditor            VARCHAR(120) NOT NULL,
    observaciones      TEXT,
    estado             ENUM('borrador','finalizada') NOT NULL DEFAULT 'borrador',
    puntaje_obtenido   INT          DEFAULT 0,
    puntaje_total_pt   INT          DEFAULT 60,
    puntaje_no_aplica  INT          DEFAULT 0,
    porcentaje         DECIMAL(5,2) DEFAULT 0,
    calificativo       VARCHAR(20),
    creado_en          DATETIME     DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE bpm_respuestas (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    auditoria_id   INT NOT NULL,
    requisito_id   INT NOT NULL,
    resultado      ENUM('cumple','no_cumple','no_aplica') NOT NULL DEFAULT 'cumple',
    observacion    VARCHAR(255),
    CONSTRAINT fk_respuestas_auditoria FOREIGN KEY (auditoria_id)
        REFERENCES bpm_auditorias(id) ON DELETE CASCADE,
    CONSTRAINT fk_respuestas_requisito FOREIGN KEY (requisito_id)
        REFERENCES bpm_requisitos(id),
    UNIQUE KEY uq_auditoria_requisito (auditoria_id, requisito_id)
) ENGINE=InnoDB;

-- ── ÍNDICES DE APOYO ─────────────────────────────────────────────────────────
CREATE INDEX idx_lotes_estado          ON lotes(estado);
CREATE INDEX idx_controles_lote        ON controles_calidad(lote_id);
CREATE INDEX idx_incidencias_lote      ON incidencias(lote_id);
CREATE INDEX idx_incidencias_estado    ON incidencias(estado);
CREATE INDEX idx_resultados_control    ON resultados_parametros(control_id);

-- ── VISTA: KPI MENSUAL (usada en dashboard / gráfico de tendencia) ───────────
CREATE OR REPLACE VIEW v_kpi_mensual AS
SELECT
    DATE_FORMAT(fecha_control, '%Y-%m')                                        AS mes,
    COUNT(*)                                                                   AS total_controles,
    SUM(CASE WHEN estado_control = 'conforme' THEN 1 ELSE 0 END)               AS controles_conformes,
    ROUND(SUM(CASE WHEN estado_control = 'conforme' THEN 1 ELSE 0 END) * 100
          / COUNT(*), 1)                                                       AS pct_conformidad
FROM controles_calidad
GROUP BY DATE_FORMAT(fecha_control, '%Y-%m');

-- ── VISTA: TRAZABILIDAD DE LOTES (usada en /trazabilidad) ────────────────────
CREATE OR REPLACE VIEW v_trazabilidad_lotes AS
SELECT
    l.id,
    l.codigo_lote,
    p.nombre                                                                    AS producto,
    p.categoria                                                                 AS categoria,
    l.fecha_produccion,
    l.cantidad_kg,
    l.estado                                                                    AS estado_lote,
    COUNT(DISTINCT cc.id)                                                       AS n_controles,
    DATE_FORMAT(MAX(cc.fecha_control), '%d/%m/%Y')                              AS ultimo_control,
    SUM(CASE WHEN cc.estado_control = 'no_conforme' THEN 1 ELSE 0 END)          AS controles_nc,
    (SELECT COUNT(*) FROM incidencias i
      WHERE i.lote_id = l.id AND i.estado IN ('abierta','en_seguimiento'))      AS incidencias_abiertas
FROM lotes l
JOIN productos p ON l.producto_id = p.id
LEFT JOIN controles_calidad cc ON cc.lote_id = l.id
GROUP BY l.id, l.codigo_lote, p.nombre, p.categoria, l.fecha_produccion,
         l.cantidad_kg, l.estado;

