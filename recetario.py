import os
import sqlite3

def conectar():
    ruta_base = os.path.dirname(os.path.abspath(__file__))
    ruta_db = os.path.join(ruta_base, "recetas.db")
    return sqlite3.connect(ruta_db)

def crear_tablas():
    conexion = conectar()
    cursor = conexion.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS ingredientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            cantidad REAL NOT NULL,
            fecha_vencimiento TEXT
        )
    """)

    try:
        cursor.execute("ALTER TABLE recetas ADD COLUMN tipo TEXT")
    except sqlite3.OperationalError:
        pass

    try:
        cursor.execute("ALTER TABLE recetas ADD COLUMN favorito INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        pass

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS recetas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            imagen TEXT,
            ingredientes TEXT,
            pasos TEXT,
            tipo TEXT,
            favorito INTEGER DEFAULT 0
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tags (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS receta_tags (
            receta_id INTEGER,
            tag_id INTEGER,
            PRIMARY KEY (receta_id, tag_id),
            FOREIGN KEY (receta_id) REFERENCES recetas (id) ON DELETE CASCADE,
            FOREIGN KEY (tag_id) REFERENCES tags (id) ON DELETE CASCADE
        )
    """)

    default_tags = ["Saludable", "Fácil", "Postre", "Plato Fuerte", "Desayuno", "Cena"]
    for tag in default_tags:
        cursor.execute("INSERT OR IGNORE INTO tags (nombre) VALUES (?)", (tag,))

    conexion.commit()
    conexion.close()

if __name__ == '__main__':
    crear_tablas()
    print("Base de datos y tablas verificadas/creadas correctamente.")
