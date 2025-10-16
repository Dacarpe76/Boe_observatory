# Se eliminan las líneas de 'sys.path' para una importación limpia y directa.

from flask import Flask, render_template, jsonify, request
import database # Se importa directamente
from filtrado_boe import clasificar_y_ordenar_por_seccion
import xml.etree.ElementTree as ET
import urllib.request
import urllib.parse
import urllib.error
import ssl
import datetime
import os
import zlib
import json
import requests

# Módulos refactorizados
import scraper
import ai_service
import rag_database

app = Flask(__name__)

DB_PATH = 'database.db'

# Setup the database and create tables if they don't exist
database.setup_database()

@app.route('/api/clear_ia_texts', methods=['POST'])
def clear_ia_texts():
    try:
        conn = database.create_connection(DB_PATH)
        cur = conn.cursor()
        cur.execute("UPDATE boe_entries SET simplified_text = NULL, analysis = NULL")
        conn.commit()
        conn.close()
        return jsonify({'status': 'ok'})
    except Exception as e:
        print(f"Error al vaciar textos IA: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/')
def index():
    if os.path.exists(DB_PATH):
        db_size_bytes = os.path.getsize(DB_PATH)
        db_size_mb = db_size_bytes / (1024 * 1024)
    else:
        db_size_mb = 0
    return render_template('boe_progress.html', db_size_mb=db_size_mb)

@app.route('/api/available_dates')
def get_available_dates():
    conn = database.create_connection(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT publication_date FROM boe_summaries")
    dates = [row[0] for row in cur.fetchall()]
    conn.close()
    return jsonify(dates)

@app.route('/api/ensure_date_downloaded/<date_str>')
def ensure_date_downloaded(date_str):
    try:
        target_date = datetime.datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({"error": "Formato de fecha inválido. Use YYYY-MM-DD."} ), 400

    conn = database.create_connection(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id FROM boe_summaries WHERE publication_date = ?", (date_str,))
    summary = cur.fetchone()
    conn.close()

    if not summary:
        print(f"No se encontró sumario para {date_str} en la BD local. Descargando...")
        scraper.get_boe_summary_for_date(target_date)
        return jsonify({"status": "downloaded"})
    
    return jsonify({"status": "exists"})

@app.route('/api/search')
def search_boe():
    query = request.args.get('q')
    if not query:
        return jsonify({"error": "Query parameter 'q' is required."}), 400
    
    resultados = scraper.search_boe_website(query)
    
    if resultados is None:
        return jsonify({"error": "Error al buscar en la web del BOE."}), 500
        
    return jsonify(resultados)

@app.route('/api/boe_entries')
def get_boe_entries_today():
    today = datetime.date.today().strftime('%Y-%m-%d')
    return get_boe_entries_by_date(today)

@app.route('/api/boe_entries/<date_str>')
def get_boe_entries_by_date(date_str):
    try:
        target_date = datetime.datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({"error": "Formato de fecha inválido. Use YYYY-MM-DD."} ), 400

    conn = database.create_connection(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT id FROM boe_summaries WHERE publication_date = ?", (date_str,))
    summary = cur.fetchone()

    if not summary:
        print(f"No se encontró sumario para {date_str}. Descargando...")
        scraper.get_boe_summary_for_date(target_date)
        cur.execute("SELECT id FROM boe_summaries WHERE publication_date = ?", (date_str,))
        summary = cur.fetchone()
        if not summary:
            conn.close()
            return jsonify([])

    summary_id = summary[0]
    cur.execute("SELECT id, title, simplified_text FROM boe_entries WHERE summary_id = ?", (summary_id,))
    all_entries_raw = cur.fetchall()
    conn.close()

    if not all_entries_raw:
        return jsonify([])

    title_to_data_map = {title: {'id': id, 'has_translation': simplified_text is not None} for id, title, simplified_text in all_entries_raw}
    all_titles = list(title_to_data_map.keys())
    classified_entries = clasificar_y_ordenar_por_seccion(all_titles)
    
    for entry in classified_entries:
        entry_data = title_to_data_map.get(entry['title'])
        if entry_data:
            entry['id'] = entry_data['id']
            entry['has_translation'] = entry_data['has_translation']
    
    return jsonify(classified_entries)

@app.route('/api/boe_entry/<entry_id>/original')
def get_original_text(entry_id):
    conn = None
    try:
        conn = database.create_connection(DB_PATH)
        cur = conn.cursor()

        # Get annexes regardless
        cur.execute("SELECT url, description, type FROM boe_annexes WHERE boe_entry_id=?", (entry_id,))
        annexes_raw = cur.fetchall()
        annexes = [{'url': url, 'description': desc, 'type': type} for url, desc, type in annexes_raw]

        cur.execute("SELECT original_text, url_xml FROM boe_entries WHERE id=?", (entry_id,))
        entry = cur.fetchone()
        
        if not entry:
            return jsonify({'error': 'Entry not found'}), 404

        original_text_compressed, url_xml = entry

        if original_text_compressed:
            try:
                original_text = zlib.decompress(original_text_compressed).decode('utf-8')
                return jsonify({'original': original_text, 'annexes': annexes})
            except (zlib.error, TypeError):
                pass

        if not url_xml:
            return jsonify({'original': 'No XML disponible.', 'annexes': annexes})

        if not url_xml.startswith(('http://', 'https://')):
            url_xml = f"https://www.boe.es{url_xml}"

        headers = {'Accept': 'application/xml'}
        req = urllib.request.Request(url_xml, headers=headers)
        context = ssl._create_unverified_context()
        with urllib.request.urlopen(req, context=context) as response:
            full_xml_content = response.read().decode('utf-8')

        root = ET.fromstring(full_xml_content)
        texto_element = root.find('texto')
        original_text = '\n'.join(p.text for p in texto_element.findall('p') if p.text) if texto_element is not None else "Contenido no encontrado."
        
        original_text_compressed = zlib.compress(original_text.encode('utf-8'))

        cur.execute("UPDATE boe_entries SET original_text = ? WHERE id = ?", (original_text_compressed, entry_id))
        conn.commit()

        return jsonify({'original': original_text, 'annexes': annexes})

    except Exception as e:
        print(f"Error fetching original text for {entry_id}: {e}")
        return jsonify({'error': 'Error procesando la entrada del BOE.'}), 500
    finally:
        if conn:
            conn.close()

@app.route('/api/boe_entry/<entry_id>/summarize', methods=['POST'])
def summarize_entry(entry_id):
    conn = None
    try:
        conn = database.create_connection(DB_PATH)
        cur = conn.cursor()
        
        # Check if summary already exists
        cur.execute("SELECT simplified_text FROM boe_entries WHERE id=?", (entry_id,))
        simplified_text_compressed = cur.fetchone()[0]

        if simplified_text_compressed:
            try:
                simplified_text = zlib.decompress(simplified_text_compressed).decode('utf-8')
                return jsonify({'simplified': simplified_text})
            except (zlib.error, TypeError):
                pass # Fall through to re-generate

        # If not, get original text to generate it
        cur.execute("SELECT original_text FROM boe_entries WHERE id=?", (entry_id,))
        original_text_compressed = cur.fetchone()[0]

        if not original_text_compressed:
            return jsonify({'error': 'El texto original no ha sido descargado aún. No se puede resumir.'}), 404
        
        original_text = zlib.decompress(original_text_compressed).decode('utf-8')

        structured_json_summary = ai_service.generate_structured_summary(original_text)
        simplified_text = ai_service.format_summary_for_display(structured_json_summary)
        
        simplified_text_compressed = zlib.compress(simplified_text.encode('utf-8'))

        cur.execute("UPDATE boe_entries SET simplified_text = ? WHERE id = ?", (simplified_text_compressed, entry_id))
        conn.commit()

        # Also add the new summary to the RAG database
        rag_database.add_or_update_document(
            text=simplified_text,
            doc_id=entry_id,
            doc_type='summary'
        )

        return jsonify({'simplified': simplified_text})

    except Exception as e:
        print(f"Error summarizing {entry_id}: {e}")
        return jsonify({'error': 'Error generando el resumen.'}), 500
    finally:
        if conn:
            conn.close()

@app.route('/api/boe_entry/<entry_id>/translate', methods=['POST'])
def translate_entry(entry_id):
    conn = None
    try:
        conn = database.create_connection(DB_PATH)
        cur = conn.cursor()
        
        # Check if translation already exists in the 'analysis' column
        cur.execute("SELECT analysis FROM boe_entries WHERE id=?", (entry_id,))
        analysis_text = cur.fetchone()[0]

        if analysis_text:
            return jsonify({'translation': analysis_text})

        # If not, get original text to generate it
        cur.execute("SELECT original_text FROM boe_entries WHERE id=?", (entry_id,))
        original_text_compressed = cur.fetchone()[0]

        if not original_text_compressed:
            return jsonify({'error': 'El texto original no ha sido descargado aún. No se puede traducir.'}), 404
        
        original_text = zlib.decompress(original_text_compressed).decode('utf-8')

        # Call the new AI service function
        plain_language_translation = ai_service.translate_to_plain_language(original_text)
        
        # Save the result to the 'analysis' column
        cur.execute("UPDATE boe_entries SET analysis = ? WHERE id = ?", (plain_language_translation, entry_id))
        conn.commit()

        # Also add the new translation to the RAG database
        rag_database.add_or_update_document(
            text=plain_language_translation,
            doc_id=entry_id,
            doc_type='translation'
        )

        return jsonify({'translation': plain_language_translation})

    except Exception as e:
        print(f"Error translating {entry_id}: {e}")
        return jsonify({'error': 'Error generando la traducción.'}), 500
    finally:
        if conn:
            conn.close()

@app.route('/chat')
def chat():
    return render_template('chat.html')

@app.route('/api/chat', methods=['POST'])
def api_chat():
    data = request.get_json()
    user_message = data.get('message')

    if not user_message:
        return jsonify({"error": "Missing message"}), 400

    url = "http://127.0.0.1:8000/completion"
    headers = {"Content-Type": "application/json"}

    try:
        with open("prompt_ia_legal.txt", "r", encoding="utf-8") as f:
            system_prompt = f.read()
    except FileNotFoundError:
        return jsonify({"error": "prompt_ia_legal.txt not found."}), 500

    full_prompt = f"{system_prompt}\n\nUsuario: {user_message}\n\nAsistente:"

    data = {
        "prompt": full_prompt,
        "n_predict": 512,
        "stream": True
    }

    try:
        response = requests.post(url, headers=headers, data=json.dumps(data), stream=True, timeout=30)
        response.raise_for_status()

        full_response = ""
        for chunk in response.iter_content(chunk_size=1024):
            if chunk:
                decoded_chunk = chunk.decode('utf-8')
                # Procesar el chunk en busca de eventos SSE
                for line in decoded_chunk.splitlines():
                    if line.startswith('data: '):
                        try:
                            json_data = json.loads(line[6:])
                            full_response += json_data.get("content", "")
                        except json.JSONDecodeError:
                            pass # Ignorar líneas que no son JSON válido

        return jsonify({"response": full_response})

    except requests.exceptions.RequestException as e:
        error_message = f"No se pudo conectar al servicio de IA en {url}. Asegúrese de que el servicio esté en ejecución. Detalles: {e}"
        print(error_message)
        return jsonify({"error": error_message}), 500

if __name__ == '__main__':
    app.run(debug=True)