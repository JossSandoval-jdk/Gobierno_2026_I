# Manual de Instalación — AGROLAC MEA01

## Requisitos previos

| Componente | Versión recomendada |
|------------|-------------------|
| Python     | 3.10 o superior |
| MySQL      | 8.0 o MariaDB 10.5+ |
| Git        | Cualquier versión reciente |

---

## 1. Clonar el repositorio

```bash
git clone <url-del-repositorio>
cd Gobierno_2026_I
```

---

## 2. Crear entorno virtual

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux / macOS
python3 -m venv venv
source venv/bin/activate
```

---

## 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

Esto instala: Flask, PyMySQL, python-dotenv, Werkzeug, pytest, entre otros.

---

## 4. Configurar base de datos

### 4.1 Crear la base de datos

Abre tu gestor MySQL (MySQL Workbench, HeidiSQL, phpMyAdmin, línea de comandos, etc.) y ejecuta:

```sql
CREATE DATABASE IF NOT EXISTS agrolac
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 4.2 Ejecutar los scripts SQL **en este orden exacto**

Es **obligatorio** respetar la secuencia. Cada script depende del anterior.

| Orden | Archivo | Qué crea |
|-------|---------|----------|
| 1° | `sql/01_schema.sql` | Tablas principales (`usuarios`, `lotes`, `controles_calidad`, `incidencias`, vistas `v_kpi_mensual`, `v_trazabilidad_lotes`) |
| 2° | `sql/agrolac_complemento_final.sql` | Tablas nuevas (`maquinas`, `procesos`, `ejecuciones_proceso`, `verificaciones_maquina`, `muestras_calidad`, `informes_calidad`, `alertas`, `decisiones_gerencia`) + amplía el `ENUM` de roles |
| 3° | `sql/agrolac_seed_final.sql` | Datos de prueba (usuarios con todos los roles, productos, lotes, controles, etc.) |

> Si usas los scripts `02_seed.sql` o `agrolac_demo_proceso.sql`, ejecútalos **después** del paso 2 (después de `agrolac_complemento_final.sql`).

#### Opción A: Desde línea de comandos

```bash
mysql -u root -p agrolac < sql/01_schema.sql
mysql -u root -p agrolac < sql/agrolac_complemento_final.sql
mysql -u root -p agrolac < sql/agrolac_seed_final.sql
```

#### Opción B: Con XAMPP (phpMyAdmin)

1. Enciende **Apache** y **MySQL** desde el panel de control de XAMPP
2. Abre el navegador en `http://localhost/phpmyadmin`
3. Haz clic en **"Nueva"** en el panel izquierdo, crea la BD `agrolac` con cotejamiento `utf8mb4_unicode_ci`
4. Selecciona la BD `agrolac` → pestaña **"SQL"**
5. Abre el archivo `sql/01_schema.sql` con un bloc de notas, copia todo el contenido y pégalo en phpMyAdmin → **"Continuar"**
6. Repite el paso 5 con `sql/agrolac_complemento_final.sql`
7. Repite el paso 5 con `sql/agrolac_seed_final.sql`

> ⚠️ No importes los archivos `.sql` directo con el botón "Importar" si son muy grandes; mejor copiar y pegar el contenido.

### 4.3 Puerto en XAMPP

Por defecto XAMPP usa **puerto 3306** para MySQL. Si el proyecto original usa el puerto 3309, asegúrate de cambiarlo en el `.env`:

```
DB_PORT=3306
```

Si por algún motivo cambiaste el puerto de MySQL en XAMPP (Config → my.ini), usa ese puerto.

---

## 5. Configurar credenciales

Crea o edita el archivo `.env` en la raíz del proyecto:

```
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=tu_contraseña
DB_NAME=agrolac
SECRET_KEY=agrolac_mea01_2026
```

| Variable | Descripción |
|----------|-------------|
| `DB_HOST` | Dirección del servidor MySQL |
| `DB_PORT` | Puerto (por defecto 3306, en el proyecto original 3309) |
| `DB_USER` | Usuario de base de datos |
| `DB_PASSWORD` | Contraseña (vacío si no tiene) |
| `DB_NAME` | Nombre de la base de datos (`agrolac`) |
| `SECRET_KEY` | Clave para sesiones Flask |

> Si tu MySQL corre en el puerto estándar 3306, cámbialo en el `.env`.

---

## 6. Verificar usuarios seed

Los scripts SQL crean usuarios de prueba. Si usaste `agrolac_seed_final.sql`, puedes consultar los usuarios con:

```sql
SELECT id, usuario, rol FROM usuarios;
```

Usuarios por defecto (contraseña según el seed):

| Usuario | Rol |
|---------|-----|
| `admin` | administrador |
| `inspector` | inspector |
| `supervisor` | supervisor_produccion |
| `gerente` | gerente_general |
| `asistente` | asistente_calidad |
| `jefe_prod` | jefe_produccion |

> Si no se cargaron, usa el script `02_seed.sql` y luego el `ALTER TABLE` del complemento para agregar los roles nuevos.

---

## 7. Ejecutar la aplicación

```bash
python main.py
```

La aplicación se iniciará en `http://127.0.0.1:5000`

---

## 8. Estructura del proyecto

```
Gobierno_2026_I/
├── main.py              # Rutas y lógica principal
├── bd.py                # Conexión a MySQL
├── auth.py              # Autenticación y roles
├── *AD.py (14 módulos)  # Acceso a datos por módulo
├── templates/           # Plantillas HTML (Jinja2)
├── static/              # CSS, JS, uploads
├── sql/                 # Scripts de base de datos
├── .env                 # Configuración (no se sube al repo)
└── requirements.txt     # Dependencias Python
```

---

## Solución de problemas comunes

**Error: `ModuleNotFoundError: No module named 'pymysql'`**
→ Activa el entorno virtual y ejecuta `pip install -r requirements.txt`

**Error: `Can't connect to MySQL server on 'localhost' (10061)`**
→ Verifica que MySQL esté corriendo y que el puerto en `.env` sea correcto

**Error: `Table 'agrolac.v_kpi_mensual' doesn't exist`**
→ Faltó ejecutar `sql/01_schema.sql` que contiene las vistas

**Error: `Unknown column 'turno' in 'field list'`**
→ Faltó ejecutar `sql/agrolac_complemento_final.sql`
