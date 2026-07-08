-- ════════════════════════════════════════════════════════════════════════════
--  AGROLAC · Sistema MEA01 — COMPLEMENTO FINAL
--  Reemplaza: 03_procesos_calidad.sql, 05_ajustes_roles_estados.sql,
--             06_consolidado_final.sql (ya no se usan, este los reemplaza).
--  Requiere que ya exista el esquema original (usuarios, productos, lotes,
--  parametros_calidad, controles_calidad, resultados_parametros, incidencias,
--  bpm_*). No los modifica, salvo el rol de usuarios (ALTER no destructivo).
-- ════════════════════════════════════════════════════════════════════════════

USE agrolac;

-- ── ROLES FINALES ────────────────────────────────────────────────────────────
ALTER TABLE usuarios
    MODIFY COLUMN rol ENUM('administrador','inspector','asistente_calidad',
                            'supervisor_produccion','jefe_produccion','gerente_general')
    NOT NULL DEFAULT 'inspector';

-- ── MÁQUINAS ─────────────────────────────────────────────────────────────────
CREATE TABLE maquinas (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    codigo      VARCHAR(30)  NOT NULL UNIQUE,
    nombre      VARCHAR(100) NOT NULL,
    tipo        VARCHAR(50),
    ubicacion   VARCHAR(100),
    estado      ENUM('operativa','mantenimiento','inactiva') NOT NULL DEFAULT 'operativa'
) ENGINE=InnoDB;

-- ── PROCESOS (por producto) ──────────────────────────────────────────────────
CREATE TABLE procesos (
    id           INT AUTO_INCREMENT PRIMARY KEY,
    producto_id  INT          NOT NULL,
    nombre       VARCHAR(100) NOT NULL,
    descripcion  TEXT,
    activo       TINYINT(1)   NOT NULL DEFAULT 1,
    CONSTRAINT fk_procesos_producto FOREIGN KEY (producto_id) REFERENCES productos(id)
) ENGINE=InnoDB;

-- ── RELACIÓN PROCESO ↔ MÁQUINA FIJA ──────────────────────────────────────────
CREATE TABLE proceso_maquinas (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    proceso_id  INT NOT NULL,
    maquina_id  INT NOT NULL,
    CONSTRAINT fk_pm_proceso FOREIGN KEY (proceso_id) REFERENCES procesos(id),
    CONSTRAINT fk_pm_maquina FOREIGN KEY (maquina_id) REFERENCES maquinas(id),
    UNIQUE KEY uq_proceso_maquina (proceso_id, maquina_id)
) ENGINE=InnoDB;

-- ── CATÁLOGO FIJO DE LABORATORIOS ────────────────────────────────────────────
CREATE TABLE laboratorios (
    id      INT AUTO_INCREMENT PRIMARY KEY,
    nombre  VARCHAR(120) NOT NULL UNIQUE,
    activo  TINYINT(1)   NOT NULL DEFAULT 1
) ENGINE=InnoDB;

-- ── EJECUCIÓN DE UN PROCESO SOBRE UN LOTE ────────────────────────────────────
-- Solo puede haber UNA ejecución activa (pendiente/en_proceso/empacando) en
-- todo el sistema a la vez (una sola área/línea). Se valida en backend, no
-- se puede forzar solo con la BD sin un trigger; queda documentado en el MD.
-- turno/fecha_turno: día 07:00–19:00 / noche 19:00–07:00.
-- verificacion_id: la verificación que habilita el inicio (propia o heredada
-- de otra ejecución del mismo turno+máquina+proceso).
-- incidencia_cancelacion_id: obligatorio si estado = 'cancelado'.
CREATE TABLE ejecuciones_proceso (
    id                        INT AUTO_INCREMENT PRIMARY KEY,
    lote_id                   INT          NOT NULL,
    proceso_id                INT          NOT NULL,
    maquina_id                INT          NOT NULL,
    responsable_produccion    VARCHAR(120) NOT NULL,
    turno                     ENUM('dia','noche') NOT NULL,
    fecha_turno               DATE         NOT NULL,
    verificacion_id           INT          NULL,
    incidencia_cancelacion_id INT          NULL,
    fecha_inicio              DATETIME     NULL,
    fecha_fin                 DATETIME     NULL,
    estado                    ENUM('pendiente_verificacion_maquina','maquina_rechazada',
                                    'en_proceso','empacando','cancelado','finalizado')
                              NOT NULL DEFAULT 'pendiente_verificacion_maquina',
    creado_en                 DATETIME     DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_ep_lote        FOREIGN KEY (lote_id)    REFERENCES lotes(id),
    CONSTRAINT fk_ep_proceso     FOREIGN KEY (proceso_id) REFERENCES procesos(id),
    CONSTRAINT fk_ep_maquina     FOREIGN KEY (maquina_id) REFERENCES maquinas(id),
    CONSTRAINT fk_ep_incidencia  FOREIGN KEY (incidencia_cancelacion_id) REFERENCES incidencias(id)
    -- fk_ep_verificacion se agrega después (referencia circular con verificaciones_maquina)
) ENGINE=InnoDB;

-- ── VISTO BUENO DE CALIDAD A LA MÁQUINA (gate previo al inicio, por turno) ──
CREATE TABLE verificaciones_maquina (
    id                 INT AUTO_INCREMENT PRIMARY KEY,
    ejecucion_id       INT          NOT NULL,
    maquina_id         INT          NOT NULL,
    inspector          VARCHAR(120) NOT NULL,
    turno              ENUM('dia','noche') NOT NULL,
    fecha_turno        DATE         NOT NULL,
    fecha_verificacion DATETIME     NOT NULL,
    resultado          ENUM('aprobada','observada','rechazada') NOT NULL,
    observaciones      TEXT,
    CONSTRAINT fk_vm_ejecucion FOREIGN KEY (ejecucion_id) REFERENCES ejecuciones_proceso(id),
    CONSTRAINT fk_vm_maquina   FOREIGN KEY (maquina_id)   REFERENCES maquinas(id)
) ENGINE=InnoDB;

-- FK diferido (dependencia circular con ejecuciones_proceso)
ALTER TABLE ejecuciones_proceso
    ADD CONSTRAINT fk_ep_verificacion FOREIGN KEY (verificacion_id)
        REFERENCES verificaciones_maquina(id);

-- ── MUESTRAS DEL PRODUCTO EN PROCESO ─────────────────────────────────────────
-- Solo 'durante' y 'final'. La muestra de materia prima al ingresar el lote
-- YA EXISTE: es controles_calidad (no se duplica aquí).
CREATE TABLE muestras_calidad (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    ejecucion_id        INT          NOT NULL,
    tipo_muestra        ENUM('durante','final') NOT NULL,
    fecha_toma          DATETIME     NOT NULL,
    tomada_por          VARCHAR(120) NOT NULL,
    enviada_laboratorio TINYINT(1)   NOT NULL DEFAULT 0,
    laboratorio_id      INT          NULL,
    fecha_envio_lab     DATE,
    fecha_resultado_lab DATE,
    resultado           ENUM('pendiente','conforme','no_conforme') NOT NULL DEFAULT 'pendiente',
    observaciones       TEXT,
    CONSTRAINT fk_mc_ejecucion   FOREIGN KEY (ejecucion_id)   REFERENCES ejecuciones_proceso(id),
    CONSTRAINT fk_mc_laboratorio FOREIGN KEY (laboratorio_id) REFERENCES laboratorios(id),
    UNIQUE KEY uq_ejecucion_tipo (ejecucion_id, tipo_muestra)
) ENGINE=InnoDB;

-- ── PARÁMETROS EVALUADOS POR MUESTRA (reusa parametros_calidad ya existente) ─
CREATE TABLE muestra_parametros (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    muestra_id      INT           NOT NULL,
    parametro_id    INT           NOT NULL,
    valor_obtenido  VARCHAR(50),
    conforme        TINYINT(1)    NOT NULL DEFAULT 1,
    observacion     VARCHAR(255),
    CONSTRAINT fk_mp_muestra   FOREIGN KEY (muestra_id) REFERENCES muestras_calidad(id) ON DELETE CASCADE,
    CONSTRAINT fk_mp_parametro FOREIGN KEY (parametro_id) REFERENCES parametros_calidad(id)
) ENGINE=InnoDB;

-- ── DOCUMENTOS ADJUNTOS DE CADA MUESTRA (informe de laboratorio, fotos) ─────
CREATE TABLE muestra_documentos (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    muestra_id     INT          NOT NULL,
    tipo_documento VARCHAR(50)  NOT NULL,
    nombre_archivo VARCHAR(150) NOT NULL,
    ruta_archivo   VARCHAR(255) NOT NULL,
    subido_por     VARCHAR(120) NOT NULL,
    fecha_subida   DATETIME     DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_md_muestra FOREIGN KEY (muestra_id) REFERENCES muestras_calidad(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ── INFORME DE CALIDAD (decisión final: venta / reproceso / merma) ─────────
CREATE TABLE informes_calidad (
    id                 INT AUTO_INCREMENT PRIMARY KEY,
    ejecucion_id       INT          NOT NULL,
    elaborado_por      VARCHAR(120) NOT NULL,
    fecha_informe      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    conclusion         ENUM('aprobado_venta','reproceso','merma') NOT NULL,
    cantidad_merma_kg  DECIMAL(10,2) NULL,
    observaciones      TEXT,
    ruta_documento     VARCHAR(255),
    CONSTRAINT fk_ic_ejecucion FOREIGN KEY (ejecucion_id) REFERENCES ejecuciones_proceso(id),
    UNIQUE KEY uq_ejecucion_informe (ejecucion_id)
) ENGINE=InnoDB;

-- ── ALERTAS DEL SISTEMA ──────────────────────────────────────────────────────
CREATE TABLE alertas (
    id               INT AUTO_INCREMENT PRIMARY KEY,
    tipo             VARCHAR(60)  NOT NULL,
    referencia_tabla VARCHAR(60)  NOT NULL,
    referencia_id    INT          NOT NULL,
    mensaje          VARCHAR(255) NOT NULL,
    nivel            ENUM('info','advertencia','critico') NOT NULL DEFAULT 'advertencia',
    estado           ENUM('nueva','vista','resuelta') NOT NULL DEFAULT 'nueva',
    rol_destino      VARCHAR(50),
    creado_en        DATETIME     DEFAULT CURRENT_TIMESTAMP,
    resuelto_en      DATETIME     NULL
) ENGINE=InnoDB;

-- ── DECISIÓN DEL GERENTE GENERAL SOBRE INCIDENCIA ESCALADA ──────────────────
CREATE TABLE decisiones_gerencia (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    incidencia_id       INT          NOT NULL,
    escalado_por        VARCHAR(120) NOT NULL,
    fecha_escalamiento  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    gerente             VARCHAR(120) NULL,
    decision            TEXT         NULL,
    accion_autorizada   VARCHAR(255) NULL,
    fecha_decision      DATETIME     NULL,
    CONSTRAINT fk_dg_incidencia FOREIGN KEY (incidencia_id) REFERENCES incidencias(id)
) ENGINE=InnoDB;

-- ── ESTADO PENDIENTE DE MUESTRAS FINALES (solicitado por supervisor) ────────
ALTER TABLE ejecuciones_proceso
    MODIFY COLUMN estado ENUM('pendiente_verificacion_maquina','maquina_rechazada',
                               'en_proceso','pendiente_muestras_finales',
                               'empacando','cancelado','finalizado')
    NOT NULL DEFAULT 'pendiente_verificacion_maquina';

-- ── ÍNDICES DE APOYO ─────────────────────────────────────────────────────────
CREATE INDEX idx_ep_lote        ON ejecuciones_proceso(lote_id);
CREATE INDEX idx_ep_estado      ON ejecuciones_proceso(estado);
CREATE INDEX idx_ep_turno       ON ejecuciones_proceso(maquina_id, turno, fecha_turno);
CREATE INDEX idx_vm_turno       ON verificaciones_maquina(maquina_id, turno, fecha_turno, resultado);
CREATE INDEX idx_mc_ejecucion   ON muestras_calidad(ejecucion_id);
CREATE INDEX idx_mp_muestra     ON muestra_parametros(muestra_id);
CREATE INDEX idx_alertas_estado ON alertas(estado);
CREATE INDEX idx_alertas_rol    ON alertas(rol_destino);
CREATE INDEX idx_dg_incidencia  ON decisiones_gerencia(incidencia_id);
