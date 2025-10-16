# database.py

import sqlite3
from sqlite3 import Error

# Ruta a la base de datos
DB_PATH = 'database.db'

def create_connection(db_file=DB_PATH):
    """ Crea una conexión a la base de datos SQLite """
    conn = None
    try:
        conn = sqlite3.connect(db_file)
        return conn
    except Error as e:
        print(e)
    return conn

def setup_database():
    """ Crea las tablas de la base de datos si no existen """
    
    sql_create_summaries_table = """
    CREATE TABLE IF NOT EXISTS boe_summaries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        publication_date TEXT NOT NULL UNIQUE,
        raw_xml TEXT
    );
    """

    sql_create_entries_table = """
    CREATE TABLE IF NOT EXISTS boe_entries (
        id TEXT PRIMARY KEY,
        summary_id INTEGER,
        title TEXT,
        department TEXT,
        pdf_url TEXT,
        url_xml TEXT,
        raw_xml_entry TEXT,
        original_text BLOB,
        simplified_text BLOB,
        analysis TEXT,
        FOREIGN KEY (summary_id) REFERENCES boe_summaries (id)
    );
    """

    sql_create_annexes_table = """
    CREATE TABLE IF NOT EXISTS boe_annexes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        boe_entry_id TEXT,
        url TEXT NOT NULL,
        type TEXT,
        description TEXT,
        FOREIGN KEY (boe_entry_id) REFERENCES boe_entries (id)
    );
    """

    conn = create_connection()
    if conn is not None:
        try:
            c = conn.cursor()
            print("Creando tabla 'boe_summaries'...")
            c.execute(sql_create_summaries_table)
            print("Creando tabla 'boe_entries'...")
            c.execute(sql_create_entries_table)
            print("Creando tabla 'boe_annexes'...")
            c.execute(sql_create_annexes_table)
            conn.commit()
            print("Base de datos configurada correctamente.")
        except Error as e:
            print(f"Error al crear las tablas: {e}")
        finally:
            conn.close()
    else:
        print("Error: No se pudo crear la conexión a la base de datos.")

# --- Bloque de ejecución para inicializar la BD ---
# Puedes ejecutar este fichero una vez para crear el archivo database.db y las tablas
if __name__ == '__main__':
    setup_database()