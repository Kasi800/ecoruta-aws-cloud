import json
from decimal import Decimal
import mysql.connector
from config import RDS_CONFIG


def _serializar(obj):
    if isinstance(obj, Decimal):
        return float(obj)
    return str(obj)


def _conectar_servidor():
    """Conecta al endpoint de RDS sin especificar base de datos para poder crearla."""
    cfg = {k: v for k, v in RDS_CONFIG.items() if k != "database"}
    return mysql.connector.connect(**cfg)


def _conectar_bd():
    return mysql.connector.connect(**RDS_CONFIG)


def crear_bd_y_tablas_rds():
    """Crea la base de datos en RDS, crea las tablas e inserta datos iniciales."""
    db_name = RDS_CONFIG["database"]
    conn_srv = _conectar_servidor()
    cur_srv = conn_srv.cursor()
    cur_srv.execute(f"CREATE DATABASE IF NOT EXISTS {db_name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
    conn_srv.commit()
    cur_srv.close()
    conn_srv.close()

    conn = _conectar_bd()
    cursor = conn.cursor()

    cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
    for t in ["canjes_recompensas", "usuarios_campus", "departamentos_campus"]:
        cursor.execute(f"DROP TABLE IF EXISTS {t};")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")

    cursor.execute("""
        CREATE TABLE departamentos_campus (
            id_departamento INT PRIMARY KEY,
            nombre_departamento VARCHAR(100) NOT NULL,
            edificio VARCHAR(50) NOT NULL
        );
    """)

    cursor.execute("""
        CREATE TABLE usuarios_campus (
            id_usuario INT PRIMARY KEY,
            id_departamento INT NOT NULL,
            nombre_completo VARCHAR(120) NOT NULL,
            rol VARCHAR(50) NOT NULL,
            email VARCHAR(120) UNIQUE NOT NULL,
            ecopuntos_saldo INT NOT NULL,
            activo BOOLEAN DEFAULT TRUE,
            FOREIGN KEY (id_departamento) REFERENCES departamentos_campus(id_departamento)
        );
    """)

    cursor.execute("""
        CREATE TABLE canjes_recompensas (
            id_canje INT PRIMARY KEY,
            id_usuario INT NOT NULL,
            comercio_local VARCHAR(100) NOT NULL,
            recompensa VARCHAR(120) NOT NULL,
            puntos_gastados INT NOT NULL,
            FOREIGN KEY (id_usuario) REFERENCES usuarios_campus(id_usuario)
        );
    """)

    departamentos = [
        (1, "Informática y Comunicaciones", "Edificio A"),
        (2, "Ciencias Experimentales", "Edificio B"),
        (3, "Tecnología Industrial", "Taller Norte")
    ]
    cursor.executemany("INSERT INTO departamentos_campus VALUES (%s, %s, %s);", departamentos)

    usuarios = [
        (1, 1, "Laura Gómez", "Alumno", "laura.gomez@instituto.edu", 450, True),
        (2, 2, "Carlos Ruiz", "Docente", "carlos.ruiz@instituto.edu", 720, True),
        (3, 1, "Elena Martín", "Alumno", "elena.martin@instituto.edu", 310, True),
        (4, 3, "Javier López", "Vecino Colaborador", "javier.lopez@barrio.org", 540, True),
        (5, 2, "Sofía Torres", "Docente", "sofia.torres@instituto.edu", 890, True)
    ]
    cursor.executemany("INSERT INTO usuarios_campus VALUES (%s, %s, %s, %s, %s, %s, %s);", usuarios)

    canjes = [
        (10, 1, "Papelería El Campus", "Descuento 15% material", 150),
        (11, 2, "Cafetería Verde", "Desayuno Ecológico", 200),
        (12, 4, "Taller BiciSur", "Revisión completa bicicleta", 300),
        (13, 5, "Librería Central", "Bono 10€ libros", 400),
        (14, 2, "Papelería El Campus", "Cuaderno reciclado", 100)
    ]
    cursor.executemany("INSERT INTO canjes_recompensas VALUES (%s, %s, %s, %s, %s);", canjes)

    conn.commit()
    cursor.close()
    conn.close()
    print(f"  -> Base de datos RDS '{db_name}' y 3 tablas relacionales creadas y pobladas.")


def ejecutar_tres_consultas_json():
    """Ejecuta 3 consultas SQL con JOIN en RDS y devuelve los resultados en formato JSON."""
    conn = _conectar_bd()
    cursor = conn.cursor(dictionary=True)

    # Consulta 1: Ranking de ecopuntos por departamento y edificio
    cursor.execute("""
        SELECT d.nombre_departamento, d.edificio, COUNT(u.id_usuario) AS total_miembros,
               SUM(u.ecopuntos_saldo) AS ecopuntos_acumulados
        FROM usuarios_campus u
        INNER JOIN departamentos_campus d ON u.id_departamento = d.id_departamento
        GROUP BY d.nombre_departamento, d.edificio
        ORDER BY ecopuntos_acumulados DESC;
    """)
    q1 = cursor.fetchall()

    # Consulta 2: Impacto en comercios locales mediante canjes de usuarios
    cursor.execute("""
        SELECT c.comercio_local, COUNT(c.id_canje) AS total_canjes,
               SUM(c.puntos_gastados) AS puntos_movilizados
        FROM canjes_recompensas c
        INNER JOIN usuarios_campus u ON c.id_usuario = u.id_usuario
        GROUP BY c.comercio_local
        ORDER BY puntos_movilizados DESC;
    """)
    q2 = cursor.fetchall()

    # Consulta 3: Usuarios activos con saldo superior a 400 puntos y su departamento
    cursor.execute("""
        SELECT u.id_usuario, u.nombre_completo, u.rol, d.nombre_departamento, u.ecopuntos_saldo
        FROM usuarios_campus u
        INNER JOIN departamentos_campus d ON u.id_departamento = d.id_departamento
        WHERE u.activo = TRUE AND u.ecopuntos_saldo > 400
        ORDER BY u.ecopuntos_saldo DESC;
    """)
    q3 = cursor.fetchall()

    cursor.close()
    conn.close()

    resultado_json = {
        "consulta_1_ecopuntos_por_departamento": q1,
        "consulta_2_impacto_comercios_locales": q2,
        "consulta_3_usuarios_destacados_campus": q3
    }
    print("  [RESULTADO - 3 Consultas SQL en RDS (Formato JSON)]:")
    print(json.dumps(resultado_json, indent=4, ensure_ascii=False, default=_serializar))
    return resultado_json