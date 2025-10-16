# scraper.py

import datetime
import urllib.request
import urllib.parse
import urllib.error
import ssl
import xml.etree.ElementTree as ET
import database
import bs4
import re
import traceback
import zlib # <-- Importar zlib para compresión

# ***** FUNCIÓN CORREGIDA *****
def get_and_store_boe_document(boe_id, url_xml):
    """
    Descarga, extrae y guarda el texto completo de un documento,
    comprimiéndolo antes de guardarlo.
    """
    if not url_xml: return
    DB_PATH = 'database.db'
    conn = database.create_connection(DB_PATH)
    if not conn: return
    
    try:
        if not url_xml.startswith('https://www.boe.es'): url_xml = f"https://www.boe.es{url_xml}"
        
        headers = {'Accept': 'application/xml'}
        req = urllib.request.Request(url_xml, headers=headers)
        context = ssl._create_unverified_context()

        with urllib.request.urlopen(req, context=context) as response:
            if response.status == 200:
                doc_xml_content = response.read().decode('utf-8')
                root = ET.fromstring(doc_xml_content)
                
                # --- Lógica de extracción de texto robusta ---
                namespace = root.tag.split('}')[0][1:] if '}' in root.tag else ''
                ns = {'boe': namespace}
                texto_element = root.find('.//boe:texto', ns)
                
                original_text = ""
                if texto_element is not None:
                    # Esta técnica reconstruye el contenido interno del tag <texto>,
                    # preservando la estructura (párrafos, preformateado, etc.)
                    original_text = (texto_element.text or '') + \
                                    ''.join(ET.tostring(child, encoding='unicode') for child in texto_element)
                
                # --- Lógica de compresión añadida ---
                original_text_compressed = zlib.compress(original_text.encode('utf-8'))

                with conn:
                    cur = conn.cursor()
                    cur.execute("UPDATE boe_entries SET original_text = ? WHERE id = ?", (original_text_compressed, boe_id))
                    print(f" -> Texto completo para {boe_id} extraído y guardado correctamente.")

    except Exception:
        print(f"Error procesando documento {boe_id}:")
        traceback.print_exc()
    finally:
        if conn: conn.close()

# El resto del fichero no cambia
def parse_and_store_boe_summary(xml_content, publication_date):
    DB_PATH = 'database.db'
    conn = database.create_connection(DB_PATH)
    if not conn: return
    try:
        with conn:
            cur = conn.cursor()
            cur.execute("INSERT OR IGNORE INTO boe_summaries (publication_date, raw_xml) VALUES (?, ?)", (publication_date, xml_content))
            cur.execute("SELECT id FROM boe_summaries WHERE publication_date = ?", (publication_date,))
            summary_id_tuple = cur.fetchone()
            if not summary_id_tuple: return
            summary_id = summary_id_tuple[0]
            root = ET.fromstring(xml_content)
            namespace = root.tag.split('}')[0][1:] if '}' in root.tag else ''
            ns = {'boe': namespace}
            entries_found = 0
            entries_to_process = []

            # Find all 'departamento' elements
            for dept_element in root.findall('.//boe:departamento', ns):
                # Get the department name from the attribute
                department_name = dept_element.get('nombre', 'Departamento no especificado')
                
                # Find all 'item' elements within this department
                for item in dept_element.findall('boe:item', ns):
                    boe_id = item.findtext('boe:identificador', None, ns)
                    if not boe_id: continue
                    
                    cur.execute("SELECT id FROM boe_entries WHERE id = ?", (boe_id,))
                    if cur.fetchone(): continue

                    title = item.findtext('boe:titulo', 'N/A', ns)
                    url_xml = item.findtext('boe:url_xml', None, ns)
                    raw_xml_entry = ET.tostring(item, encoding='unicode')
                    
                    cur.execute("""
                        INSERT OR IGNORE INTO boe_entries (id, summary_id, title, department, pdf_url, url_xml, raw_xml_entry)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (boe_id, summary_id, title, department_name, item.findtext('boe:url_pdf', None, ns), url_xml, raw_xml_entry))
                    
                    if cur.rowcount > 0:
                        entries_found += 1
                        if url_xml: entries_to_process.append((boe_id, url_xml))

            print(f"Procesado sumario para {publication_date}. Se encontraron {entries_found} entradas.")
        
        # Descarga de textos completos fuera de la transacción principal (DESACTIVADO PARA LAZY LOADING)
        # for boe_id, url_xml in entries_to_process:
        #     get_and_store_boe_document(boe_id, url_xml)

    except Exception:
        print(f"Ocurrió un error CRÍTICO durante el procesamiento del XML:")
        traceback.print_exc()
    finally:
        if conn: conn.close()

def get_boe_summary_for_date(target_date):
    date_str_url = target_date.strftime('%Y%m%d')
    date_str_db = target_date.strftime('%Y-%m-%d')
    url = f"https://boe.es/datosabiertos/api/boe/sumario/{date_str_url}"
    print(f"Intentando descargar el sumario del BOE desde: {url}")
    headers = {'Accept': 'application/xml'}
    req = urllib.request.Request(url, headers=headers)
    context = ssl._create_unverified_context()
    try:
        with urllib.request.urlopen(req, context=context) as response:
            if response.status == 200:
                content = response.read().decode('utf-8')
                print("Sumario del BOE descargado con éxito.")
                parse_and_store_boe_summary(content, date_str_db)
    except urllib.error.HTTPError as e:
        if e.code == 404: print(f"No se encontró sumario para {date_str_db} (puede ser festivo).")
        else: print(f"Error HTTP: {e}")
    except Exception:
        print(f"Ocurrió un error inesperado en la descarga:")
        traceback.print_exc()

def search_boe_website(query: str) -> list:
    base_url = "https://boe.es/buscar/boe.php"
    params = {'campo[1]': 'TITULOS', 'dato[1]': query, 'page_hits': '50', 'sort_field[0]': 'FPU', 'sort_order[0]': 'desc', 'accion': 'Buscar'}
    url = base_url + '?' + urllib.parse.urlencode(params, doseq=True)
    print(f"Buscando en TÍTULOS del BOE: {url}")
    headers = {'User-Agent': 'Mozilla/5.0'}
    req = urllib.request.Request(url, headers=headers)
    context = ssl._create_unverified_context()
    try:
        with urllib.request.urlopen(req, context=context) as response:
            html = response.read().decode('utf-8')
        soup = bs4.BeautifulSoup(html, 'html.parser')
        resultados = []
        for li in soup.find_all('li', class_='resultado-busqueda'):
            id_link = li.find('a', href=re.compile(r'/buscar/doc.php\?id='))
            if not id_link: continue
            boe_id_match = re.search(r'id=([A-Z0-9\-]+)', id_link['href'])
            if not boe_id_match: continue
            boe_id = boe_id_match.group(1)
            if any(r['id'] == boe_id for r in resultados): continue
            title = "Título no encontrado"
            for p in li.find_all('p'):
                if not p.has_attr('class'):
                    title = p.get_text(strip=True)
                    break
            fecha_iso = ''
            date_p = li.find('p', class_='linea-pub')
            if date_p:
                m = re.search(r'(\d{2})/(\d{2})/(\d{4})', date_p.get_text())
                if m:
                    day, month, year = m.groups()
                    fecha_iso = f"{year}-{month}-{day}"
            url_doc = urllib.parse.urljoin('https://boe.es', id_link['href'])
            resultados.append({ 'id': boe_id, 'title': title, 'date': fecha_iso, 'url': url_doc, 'has_translation': False, 'seccion': 'Búsqueda' })
        print(f"Búsqueda completada. Se encontraron {len(resultados)} resultados.")
        return resultados
    except Exception as e:
        print(f"Error en el scraping de búsqueda: {e}")
        traceback.print_exc()
        return []