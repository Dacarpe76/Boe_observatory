Proyecto: Plataforma Automatizada "Observatorio del BOE"

**Concepto:** Una plataforma de software que extrae, analiza y presenta automáticamente el contenido del Boletín Oficial del Estado (BOE). El sistema simplifica la jerga legal a un lenguaje comprensible y la contrasta con propuestas de reforma del Estado extraídas de una base de datos de libros de referencia.

**Misión:**
1.  **Automatizar la Ingesta:** Capturar diariamente el contenido relevante del BOE sin intervención manual.
2.  **Simplificar con IA:** "Traducir" el complejo lenguaje jurídico-administrativo a un formato claro y directo para el ciudadano medio.
3.  **Aportar Contexto y Visión Crítica:** Enlazar la legislación diaria con ideas y propuestas de reforma existentes, fomentando un análisis más profundo de la actualidad.
4.  **Presentación Web:** Mostrar los resultados en una página web pública, simple y de fácil acceso.

**Componentes Clave:**
* **Scraper/Parser:** Módulo encargado de conectarse a la web del BOE, descargar el sumario y los textos de las disposiciones en formato XML, y extraer el contenido de texto limpio.
* **Núcleo de IA:**
    * **Módulo de Simplificación:** Utiliza un LLM (Modelo Lingüístico Grande) para reescribir los textos legales en un lenguaje llano.
    * **Módulo de Análisis Comparativo:** Utiliza una técnica de RAG (Generación Aumentada por Recuperación) para comparar la publicación del BOE con el contenido de una base de datos vectorializada de libros sobre reforma del Estado.
* **Base de Datos:** Almacena los textos originales del BOE, los resúmenes generados por la IA, los análisis comparativos y la "Biblioteca de Visiones" (el contenido de los libros).
* **API Backend:** Un servicio que expone los datos procesados para que puedan ser consumidos por el frontend.
* **Frontend (Página Web):** La interfaz pública donde los usuarios pueden leer los análisis diarios.

**Flujo de Trabajo Automatizado:**
1.  Un *cron job* activa el *scraper* diariamente.
2.  El *scraper* obtiene el nuevo contenido del BOE y lo almacena en la base de datos.
3.  El contenido nuevo dispara la ejecución de los módulos de IA para su simplificación y análisis.
4.  Los resultados se guardan en la base de datos.
5.  La página web consulta la API para mostrar siempre el último análisis disponible.