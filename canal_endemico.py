from urllib.parse import quote_plus
import numpy as np
import pandas as pd
from sqlalchemy import create_engine

# Configuración de conexión a MySQL 
DB_USER = "tu_user"
DB_PASS = "tu_password"
DB_HOST = "localhost"
DB_PORT = 3306
DB_NAME = "vigilancia_hospitalaria"

engine = create_engine(f"mysql+pymysql://{DB_USER}:{quote_plus(DB_PASS)}@{DB_HOST}:{DB_PORT}/{DB_NAME}")

# 1. Leer datos limpios desde MySQL
df = pd.read_sql("SELECT departamento, codigo_cie10, diagnostico, anio_epi, semana_epi FROM consultas", con=engine)

# 2. Agrupar casos por semana epidemiológica (excluyendo semana 53 si existiera)
df = df[df["semana_epi"] <= 52]
conteo = (
    df.groupby(["departamento", "codigo_cie10", "diagnostico", "anio_epi", "semana_epi"])
    .size()
    .reset_index(name="casos")
)

# 3. Separar línea base histórica (2022-2025) y año de evaluación (2026 hasta semana 49)
historico = conteo[conteo["anio_epi"] < 2026]
actual_2026 = conteo[(conteo["anio_epi"] == 2026) & (conteo["semana_epi"] <= 49)].copy()

# 4. Calcular percentiles históricos (Canal Endémico) por departamento, diagnóstico y semana
umbrales = (
    historico.groupby(["departamento", "codigo_cie10", "diagnostico", "semana_epi"])["casos"]
    .agg(
        p25_exito=lambda x: np.percentile(x, 25),
        p50_seguridad=lambda x: np.percentile(x, 50),
        p75_alarma=lambda x: np.percentile(x, 75),
    )
    .reset_index()
)

# 5. Cruzar 2026 contra los umbrales históricos y clasificar el estado epidemiológico
canal = pd.merge(
    actual_2026,
    umbrales,
    on=["departamento", "codigo_cie10", "diagnostico", "semana_epi"],
    how="left"
)

def clasificar_zona(fila):
    if fila["casos"] > fila["p75_alarma"]:
        return "Brote"
    elif fila["casos"] > fila["p50_seguridad"]:
        return "Alarma"
    elif fila["casos"] > fila["p25_exito"]:
        return "Seguridad"
    return "Éxito"

canal["zona_epidemiologica"] = canal.apply(clasificar_zona, axis=1)

# 6. Guardar resultados en MySQL y CSV para el reporte PDF y Power BI
canal.to_csv("data_clean/canal_endemico_2026.csv", index=False, encoding="utf-8")
canal.to_sql("canal_endemico_2026", con=engine, if_exists="replace", index=False)

# 7. Mostrar alertas activas de brote en las últimas semanas
alertas = canal[(canal["zona_epidemiologica"] == "Brote") & (canal["semana_epi"] >= 44)]
print(f"Tabla 'canal_endemico_2026' guardada en MySQL ({len(canal)} filas).")
print("\n--- ALERTAS DE BROTE DETECTADAS (SEMANAS 44 A 49 DE 2026) ---")
print(alertas[["departamento", "codigo_cie10", "diagnostico", "semana_epi", "casos", "p75_alarma"]].to_string(index=False))