"""
Este script filtra y clasifica los titulares del Boletín Oficial del Estado (BOE).
Puede operar de dos maneras:
1. Filtrado por relevancia: Usando PALABRAS_CLAVE y PALABRAS_EXCLUIDAS (lógica antigua).
2. Clasificación por sección: Organizando las entradas según la estructura del BOE (lógica nueva).
"""

# --- Listas de Palabras Clave (Filtrado de Relevancia) ---

PALABRAS_CLAVE = [
    "derechos", "leyes", "normativas", "impuestos", "servicios públicos", "violencia de género", 
    "seguridad", "consumo", "juego", "salud", "sanidad", "educación", "universidad", "vivienda", 
    "alquiler", "empleo", "laboral", "pensiones", "medio ambiente", "transporte", "ministerio", 
    "administración pública", "subvenciones", "ayudas", "becas", "proceso selectivo", "convocatoria", "oposiciones"
]

PALABRAS_EXCLUIDAS = [
    "nombramiento", "nombra", "cese", "jubilación", "convocatoria de libre designación", 
    "expedir Real Carta de Sucesión", "Conde de", "Marqués de", "formalización de contratos", 
    "licitación de", "convenio entre"
]

# --- Datos de Muestra para Pruebas ---

BOE_DEL_DIA = [
    "Resolución de 19 de septiembre de 2025, de la Universidad de Granada, por la que se nombran Catedráticas y Catedráticos de Universidad.",
    "Ley 15/2025, de 2 de octubre, de impulso de la actividad económica.",
    "Anuncio de licitación de la Junta de Contratación del Ministerio de Hacienda.",
    "Real Decreto 10/2025, de 5 de octubre, por el que se adoptan medidas urgentes.",
    "Disposiciones generales del Ministerio de Sanidad sobre la campaña de vacunación.",
    "Orden PJC/1089/2025, de 26 de septiembre, por la que se manda expedir Real Carta de Sucesión como Conde de Baños."
]

# --- Nueva Función de Clasificación por Sección ---

def clasificar_y_ordenar_por_seccion(entradas_boe):
    """
    Clasifica y ordena las entradas del BOE según la sección estructural.
    """
    SECCIONES_ORDEN = {
        "Disposiciones generales": 1,
        "Leyes y reales decretos": 2,
        "Resoluciones": 3,
        "Anuncios generales": 4,
        "Otros": 5
    }

    def _obtener_seccion(titular):
        titular_lower = titular.lower()
        if "disposiciones generales" in titular_lower or titular_lower.startswith("acuerdo"):
            return "Disposiciones generales"
        if "ley" in titular_lower or "real decreto" in titular_lower or titular_lower.startswith("orden"):
            return "Leyes y reales decretos"
        if "resolución" in titular_lower or "resolucion" in titular_lower:
            return "Resoluciones"
        if "anuncio" in titular_lower:
            return "Anuncios generales"
        return "Otros"

    clasificadas = []
    for titular in set(entradas_boe):
        seccion = _obtener_seccion(titular)
        clasificadas.append({'title': titular, 'seccion': seccion})

    # Ordenar la lista según el orden definido en SECCIONES_ORDEN
    clasificadas.sort(key=lambda x: SECCIONES_ORDEN.get(x['seccion'], 99))
    return clasificadas

# --- Antigua Función de Filtrado (Conservada) ---

def categorizar_y_ordenar_entradas(entradas_boe, palabras_clave, palabras_excluidas):
    """
    Categoriza y ordena las entradas del BOE en tres grupos: incluir, neutral y excluir.
    """
    categorizadas = []
    for titular in set(entradas_boe):
        titular_lower = titular.lower()
        categoria = 'neutral'
        if any(palabra.lower() in titular_lower for palabra in palabras_excluidas):
            categoria = 'excluir'
        elif any(palabra.lower() in titular_lower for palabra in palabras_clave):
            categoria = 'incluir'
        categorizadas.append({'title': titular, 'category': categoria})
    
    orden_categorias = {'incluir': 0, 'neutral': 1, 'excluir': 2}
    categorizadas.sort(key=lambda x: orden_categorias[x['category']])
    return categorizadas

# --- Bloque de Ejecución Principal ---

if __name__ == "__main__":
    print(f"Clasificando {len(BOE_DEL_DIA)} entradas del BOE por sección...")
    
    entradas_clasificadas = clasificar_y_ordenar_por_seccion(BOE_DEL_DIA)

    print("\n--- Entradas del BOE por Sección (Ordenadas) ---")
    for i, entrada in enumerate(entradas_clasificadas, 1):
        print(f"{i}. [{entrada['seccion']}] {entrada['title']}")