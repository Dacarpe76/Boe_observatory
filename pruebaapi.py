# 1. Importa la librería de Google
import google.generativeai as genai

# 2. Configura tu API Key
genai.configure(api_key="AIzaSyA6dgv4zsKP1XATASUshV02TvohpBmgpxY")

# 3. Imprime una cabecera para que la lista sea clara
print("Modelos disponibles que soportan 'generateContent':")
print("-------------------------------------------------")

# 4. Obtiene la lista de todos los modelos y la recorre
for m in genai.list_models():
  # 5. Comprueba si el modelo es compatible con la función 'generateContent'
  if 'generateContent' in m.supported_generation_methods:
    # 6. Si es compatible, imprime su nombre
    print(m.name)