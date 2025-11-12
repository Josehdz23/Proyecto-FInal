from recetario import conectar
from datetime import datetime
import json
import random

SEPARADOR_PASOS = "|||---|||"
SEPARADOR_INGREDIENTES = "|||ING|||"
CONFIG_FILE = "config.json"

class Receta:
    def __init__(self, id, nombre, imagen, ingredientes_str, pasos_str, tags_str, favorito):
        self.id = id
        self.nombre = nombre
        self.imagen = imagen
        self.ingredientes = ingredientes_str.split(SEPARADOR_INGREDIENTES) if ingredientes_str else []
        self.pasos = pasos_str.split(SEPARADOR_PASOS) if pasos_str else []
        self.tags = tags_str.split(",") if tags_str else []
        self.favorito = favorito

class Ingrediente:
    def __init__(self, id, nombre, cantidad, fecha_vencimiento):
        self.id = id
        self.nombre = nombre
        self.cantidad = cantidad
        self.fecha_vencimiento = fecha_vencimiento

def obtener_todos_los_tags():
    try:
        conexion = conectar()
        cursor = conexion.cursor()
        cursor.execute("SELECT nombre FROM tags ORDER BY nombre")
        filas = cursor.fetchall()
        conexion.close()
        return [fila[0] for fila in filas]
    except Exception as e:
        print(f"Error al obtener tags: {e}")
        return []

def obtener_receta_del_dia():
    try:
        with open(CONFIG_FILE, 'r') as f:
            config = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        config = {"id_receta_anterior": None, "fecha": None}

    hoy = datetime.now().date().isoformat()

    if config.get("fecha") == hoy and config.get("id_receta_anterior") is not None:
        recetas = obtener_recetas(id_especifico=config.get("id_receta_anterior"))
        if recetas:
            return recetas[0]
    
    recetas = obtener_recetas()
    if not recetas:
        return None

    id_anterior = config.get("id_receta_anterior")
    posibles_recetas = [r for r in recetas if r.id != id_anterior]

    if not posibles_recetas:
        posibles_recetas = recetas

    nueva_receta = random.choice(posibles_recetas)
    
    config["id_receta_anterior"] = nueva_receta.id
    config["fecha"] = hoy

    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f)

    return nueva_receta

def obtener_recetas(search_text="", categoria="Todas", id_especifico=None):
    try:
        conexion = conectar()
        cursor = conexion.cursor()
        
        query = """
            SELECT r.id, r.nombre, r.imagen, r.ingredientes, r.pasos, r.favorito, GROUP_CONCAT(t.nombre) as tags
            FROM recetas r
            LEFT JOIN receta_tags rt ON r.id = rt.receta_id
            LEFT JOIN tags t ON rt.tag_id = t.id
        """
        params = []
        conditions = []

        if id_especifico:
            conditions.append("r.id = ?")
            params.append(id_especifico)
        else:
            if search_text:
                conditions.append("r.nombre LIKE ?")
                params.append(f"%{search_text}%")
            
            if categoria == "Favoritos":
                conditions.append("r.favorito = 1")
            elif categoria != "Todas":
                # Subconsulta para encontrar recetas que tienen un tag específico
                conditions.append("r.id IN (SELECT receta_id FROM receta_tags JOIN tags ON tags.id = receta_tags.tag_id WHERE tags.nombre = ?)")
                params.append(categoria)
            
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        query += " GROUP BY r.id"
            
        cursor.execute(query, params)
        filas = cursor.fetchall()
        conexion.close()
        
        recetas = [Receta(id, nombre, imagen, ingredientes, pasos, tags, favorito) for id, nombre, imagen, ingredientes, pasos, favorito, tags in filas]
        return recetas
    except Exception as e:
        print(f"Error al obtener recetas: {e}")
        return []

def toggle_favorito(id_receta):
    try:
        conexion = conectar()
        cursor = conexion.cursor()
        cursor.execute("UPDATE recetas SET favorito = NOT favorito WHERE id = ?", (id_receta,))
        conexion.commit()
        conexion.close()
        return True
    except Exception as e:
        print(f"Error al cambiar favorito: {e}")
        return False

def obtener_ingredientes():
    try:
        conexion = conectar()
        cursor = conexion.cursor()
        cursor.execute("SELECT id, nombre, cantidad, fecha_vencimiento FROM ingredientes")
        filas = cursor.fetchall()
        conexion.close()
        
        ingredientes = [Ingrediente(id, nombre, cantidad, fecha) for id, nombre, cantidad, fecha in filas]
        return ingredientes
    except Exception as e:
        print(f"Error al obtener ingredientes: {e}")
        return []

def agregar_nueva_receta(nombre, imagen_ruta, ingredientes, pasos, tags):
    if not nombre or not nombre.strip():
        return False, "El nombre de la receta no puede estar vacío."
    if not ingredientes:
        return False, "Debe haber al menos un ingrediente."
    if not pasos:
        return False, "Debe haber al menos un paso."
    
    ingredientes_str = SEPARADOR_INGREDIENTES.join(ingredientes)
    pasos_str = SEPARADOR_PASOS.join(pasos)

    conexion = None
    try:
        conexion = conectar()
        cursor = conexion.cursor()

        cursor.execute("BEGIN TRANSACTION")

        cursor.execute("INSERT INTO recetas (nombre, imagen, ingredientes, pasos) VALUES (?, ?, ?, ?)",
                       (nombre, imagen_ruta, ingredientes_str, pasos_str))
        receta_id = cursor.lastrowid

        if tags:
            placeholders = ', '.join('?' for _ in tags)
            cursor.execute(f"SELECT id FROM tags WHERE nombre IN ({placeholders})", tags)
            tag_ids = [row[0] for row in cursor.fetchall()]
            
            for tag_id in tag_ids:
                cursor.execute("INSERT INTO receta_tags (receta_id, tag_id) VALUES (?, ?)", (receta_id, tag_id))

        conexion.commit()
        return True, "Receta agregada correctamente ✅"
    except Exception as e:
        if conexion:
            conexion.rollback()
        print(f"Error al guardar receta: {e}") 
        return False, f"Ocurrió un error al guardar la receta."
    finally:
        if conexion:
            conexion.close()

def actualizar_receta(id_receta, nombre, imagen_ruta, ingredientes, pasos, tags):
    if not nombre or not nombre.strip():
        return False, "El nombre de la receta no puede estar vacío."
    if not ingredientes:
        return False, "Debe haber al menos un ingrediente."
    if not pasos:
        return False, "Debe haber al menos un paso."

    ingredientes_str = SEPARADOR_INGREDIENTES.join(ingredientes)
    pasos_str = SEPARADOR_PASOS.join(pasos)

    conexion = None
    try:
        conexion = conectar()
        cursor = conexion.cursor()
        cursor.execute("BEGIN TRANSACTION")

        cursor.execute("UPDATE recetas SET nombre = ?, imagen = ?, ingredientes = ?, pasos = ? WHERE id = ?",
                       (nombre, imagen_ruta, ingredientes_str, pasos_str, id_receta))

        cursor.execute("DELETE FROM receta_tags WHERE receta_id = ?", (id_receta,))
        if tags:
            placeholders = ', '.join('?' for _ in tags)
            cursor.execute(f"SELECT id FROM tags WHERE nombre IN ({placeholders})", tags)
            tag_ids = [row[0] for row in cursor.fetchall()]
            
            for tag_id in tag_ids:
                cursor.execute("INSERT INTO receta_tags (receta_id, tag_id) VALUES (?, ?)", (id_receta, tag_id))

        conexion.commit()
        return True, "Receta actualizada correctamente ✅"
    except Exception as e:
        if conexion:
            conexion.rollback()
        print(f"Error al actualizar la receta: {e}")
        return False, "Ocurrió un error al actualizar la receta."
    finally:
        if conexion:
            conexion.close()

def agregar_nuevo_ingrediente(nombre, cantidad, fecha):
    if not nombre or not nombre.strip():
        return False, "El nombre del ingrediente no puede estar vacío."
    if not cantidad:
        return False, "La cantidad no puede estar vacía."
    
    try:
        float(cantidad)
    except ValueError:
        return False, "La cantidad debe ser un número válido."

    if fecha:
        try:
            fecha_ingresada = datetime.strptime(fecha, '%Y-%m-%d').date()
            hoy = datetime.now().date()

            if fecha_ingresada <= hoy:
                return False, "La fecha de vencimiento debe ser mayor a la fecha actual."

        except ValueError:
            return False, "El formato de la fecha debe ser YYYY-MM-DD."

    try:
        conexion = conectar()
        cursor = conexion.cursor()
        cursor.execute("INSERT INTO ingredientes (nombre, cantidad, fecha_vencimiento) VALUES (?, ?, ?)",
                       (nombre, cantidad, fecha))
        conexion.commit()
        conexion.close()
        return True, "Ingrediente agregado correctamente ✅"
    except Exception as e:
        print(f"Error al guardar ingrediente: {e}")
        return False, "Ocurrió un error al guardar el ingrediente."

def actualizar_ingrediente(id_ingrediente, nombre, cantidad, fecha):
    if not nombre or not nombre.strip():
        return False, "El nombre del ingrediente no puede estar vacío."
    if not cantidad:
        return False, "La cantidad no puede estar vacía."
    
    try:
        float(cantidad)
    except ValueError:
        return False, "La cantidad debe ser un número válido."

    if fecha:
        try:
            datetime.strptime(fecha, '%Y-%m-%d')
        except ValueError:
            return False, "El formato de la fecha debe ser YYYY-MM-DD."

    try:
        conexion = conectar()
        cursor = conexion.cursor()
        cursor.execute("UPDATE ingredientes SET nombre = ?, cantidad = ?, fecha_vencimiento = ? WHERE id = ?",
                       (nombre, cantidad, fecha, id_ingrediente))
        conexion.commit()
        conexion.close()
        return True, "Ingrediente actualizado correctamente ✅"
    except Exception as e:
        print(f"Error al actualizar el ingrediente: {e}")
        return False, "Ocurrió un error al actualizar el ingrediente."

def borrar_receta(id_receta):
    try:
        conexion = conectar()
        cursor = conexion.cursor()
        cursor.execute("DELETE FROM recetas WHERE id = ?", (id_receta,))
        conexion.commit()
        conexion.close()
        return True, "Receta borrada correctamente ✅"
    except Exception as e:
        print(f"Error al borrar receta: {e}")
        return False, "Ocurrió un error al borrar la receta."

def borrar_ingrediente(id_ingrediente):
    try:
        conexion = conectar()
        cursor = conexion.cursor()
        cursor.execute("DELETE FROM ingredientes WHERE id = ?", (id_ingrediente,))
        conexion.commit()
        conexion.close()
        return True, "Ingrediente borrado correctamente ✅"
    except Exception as e:
        print(f"Error al borrar ingrediente: {e}")
        return False, "Ocurrió un error al borrar el ingrediente."
