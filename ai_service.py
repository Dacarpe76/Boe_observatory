# ai_service.py

import google.generativeai as genai
import json
import traceback

# Clave hardcodeada según solicitado para entorno de pruebas
API_KEY = "AIzaSyA6dgv4zsKP1XATASUshV02TvohpBmgpxY"
genai.configure(api_key=API_KEY)

# --- CAMBIO REALIZADO AQUÍ ---
# Se actualiza al modelo más avanzado disponible actualmente.
MODEL = genai.GenerativeModel('gemini-2.5-flash')


def generate_structured_summary(text: str) -> str:
    """
    Paso 1: Convierte texto legal en bruto a un JSON estructurado.
    """
    prompt = f"""
    Analiza el siguiente texto legal. Extrae un resumen claro para un ciudadano, los colectivos afectados,
    los 3 puntos clave más importantes y la fecha o condición de entrada en vigor.
    Devuelve el resultado exclusivamente en formato JSON con las claves "resumen", "afectados", "puntos_clave" y "vigor".
    El texto es:

    {text}
    """
    try:
        response = MODEL.generate_content(prompt)
        
        if not response.parts:
            if hasattr(response, 'prompt_feedback') and response.prompt_feedback.block_reason:
                print(f"Error en IA (Paso 1 - JSON): Bloqueado por seguridad. Razón: {response.prompt_feedback.block_reason.name}")
                error_msg = f"El análisis fue bloqueado por políticas de seguridad (Razón: {response.prompt_feedback.block_reason.name})."
            else:
                error_msg = "La respuesta de la IA en el paso 1 fue bloqueada o está vacía."
            return json.dumps({"resumen": error_msg, "afectados": [], "puntos_clave": [], "vigor": ""})

        cleaned_response = response.text.strip().replace('```json', '').replace('```', '')
        json.loads(cleaned_response)
        return cleaned_response
    except Exception:
        print(f"Error en IA (Paso 1 - JSON):")
        traceback.print_exc()
        return json.dumps({"resumen": "No se pudo generar el análisis JSON.", "afectados": [], "puntos_clave": [], "vigor": ""})

def format_summary_for_display(json_summary: str) -> str:
    """
    Paso 2: Usa el prompt original para formatear el JSON en texto plano.
    """
    try:
        with open('prompt_ia_legal.txt', 'r', encoding='utf-8') as f:
            prompt_template = f.read()
    except FileNotFoundError:
        return "Error: No se encontró el archivo 'prompt_ia_legal.txt'."

    full_prompt = f"{prompt_template}\n\n{json_summary}"
    
    try:
        response = MODEL.generate_content(full_prompt)
        
        if not response.parts:
            if hasattr(response, 'prompt_feedback') and response.prompt_feedback.block_reason:
                print(f"Error en IA (Paso 2 - Formato): Bloqueado por seguridad. Razón: {response.prompt_feedback.block_reason.name}")
                return f"El formateo del resumen fue bloqueado por políticas de seguridad (Razón: {response.prompt_feedback.block_reason.name})."
            return "La respuesta de la IA en el paso 2 fue bloqueada o está vacía."

        return response.text.strip()
    except Exception:
        print(f"Error en IA (Paso 2 - Formato):")
        traceback.print_exc()
        return "No se pudo formatear el resumen debido a un error técnico."

def translate_to_plain_language(text: str) -> str:
    """
    Calls the AI model to translate a legal text to plain language.
    """
    prompt = f"""
Actúa como un experto en comunicación y derecho. Tu tarea es "traducir" el siguiente texto legal, extraído del Boletín Oficial del Estado (BOE), a un lenguaje llano y comprensible para una persona sin conocimientos jurídicos.

**Instrucciones Clave:**
1.  **Simplifica, no omitas:** No se trata de un resumen. Debes explicar el contenido completo del texto, pero usando palabras sencillas y estructuras de frases claras.
2.  **Define jerga:** Si encuentras un término técnico inevitable (ej: "recurso de alzada", "silencio administrativo"), explícalo brevemente la primera vez que aparezca.
3.  **Usa analogías:** Si es posible, utiliza analogías o ejemplos prácticos para ilustrar los puntos más complejos.
4.  **Enfoque en el "qué" y el "para qué":** Céntrate en explicar qué significa la norma, a quién afecta y qué consecuencias prácticas tiene.
5.  **Mantén la neutralidad:** No añadas opiniones ni interpretaciones que no se desprendan directamente del texto.
6.  **Disclaimer Obligatorio:** Empieza siempre la respuesta con el siguiente aviso en negrita:
    **"Atención: Esta es una explicación en lenguaje llano y no tiene validez legal. Para cualquier uso oficial, consulta siempre el texto original del BOE."**

**Texto a traducir:**
---
{text}
---
"""
    try:
        response = MODEL.generate_content(prompt)
        
        if not response.parts:
            if hasattr(response, 'prompt_feedback') and response.prompt_feedback.block_reason:
                reason = response.prompt_feedback.block_reason.name
                print(f"Error en IA (Traducción): Bloqueado por seguridad. Razón: {reason}")
                return f"La traducción fue bloqueada por políticas de seguridad (Razón: {reason})."
            return "La respuesta de la IA para la traducción fue bloqueada o está vacía."

        return response.text.strip()
    except Exception:
        print(f"Error en IA (Traducción):")
        traceback.print_exc()
        return "No se pudo generar la traducción a lenguaje llano debido a un error técnico."
