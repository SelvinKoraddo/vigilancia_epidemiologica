# Sistema de Vigilancia Epidemiológica y Alerta Temprana Hospitalaria

Pipeline integral de ingeniería y análisis de datos clínicos desarrollado en **Python, MySQL y Power BI** para consolidar atenciones hospitalarias, detectar brotes epidémicos mediante canales endémicos y automatizar boletines ejecutivos.

## Vista previa del tablero ejecutivo en Power BI
![Dashboard Vigilancia Epidemiológica](docs/dashboard_preview.png)

## Arquitectura del flujo de datos
1. **Ingesta y ETL (`etl_limpieza.py`):** Consolidación de reportes hospitalarios CSV, deduplicación por ID de consulta, estandarización de fechas mixtas a Semana Epidemiológica ISO, imputación de códigos CIE-10 faltantes, depuración de edades inválidas y carga en **MySQL** (`vigilancia_hospitalaria.consultas`).
2. **Modelo bioestadístico (`canal_endemico.py`):** Cálculo de percentiles históricos (P25, P50 y P75) por departamento, diagnóstico y semana epidemiológica para clasificar el riesgo en zonas de *Éxito*, *Seguridad*, *Alarma* y *Brote*.
3. **Automatización de reportes (`generar_boletin.py`):** Generación automática de gráficos de canal endémico (`Matplotlib`) y boletines situacionales en PDF (`FPDF2`).
4. **Inteligencia de negocios (`Dashboard_Vigilancia_Epidemiologica.pbix`):** Modelo relacional `1:*`, semáforo dinámico de alertas y métricas DAX de letalidad y carga asistencial.

## Estructura del repositorio
```text
vigilancia_epidemiologica/
├── data_raw/                                   # Reportes hospitalarios crudos (CSV)
├── data_clean/                                 # Base maestra depurada y tabla de canal endémico
├── docs/                                       # Capturas visuales para documentación
├── reportes/                                   # Boletines epidemiológicos generados en PDF
├── generar_datos.py                            # Simulador de registros clínicos con anomalías
├── etl_limpieza.py                             # Proceso ETL y carga a MySQL
├── canal_endemico.py                           # Algoritmo de detección temprana de brotes
├── generar_boletin.py                          # Generador automatizado de boletín PDF
├── Dashboard_Vigilancia_Epidemiologica.pbix    # Tablero interactivo en Power BI
├── requirements.txt
└── README.md
```
## Ejecución

1. Instalar dependencias: `pip install -r requirements.txt`.
2. Configurar las credenciales de MySQL (`DB_USER`, `DB_PASS`) en los scripts Python.
3. Ejecutar en orden: `generar_datos.py` → `etl_limpieza.py` → `canal_endemico.py` → `generar_boletin.py`.