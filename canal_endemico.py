from urllib.parse import quote_plus
import numpy as np
import pandas as pd
from sqlalchemy import create_engine

# Configuración de conexión a MySQL 
DB_USER = "user"
DB_PASS = "password"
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

# 3. Separar línea base histórica (< 2026) y año de evaluación (2026 hasta semana 49)
historico = conteo[conteo["anio_epi"] < 2026]
actual_2026 = conteo[(conteo["anio_epi"] == 2026) & (conteo["semana_epi"] <= 49)].copy()
anios_historicos = sorted(historico["anio_epi"].unique())

# 4. Calcular percentiles históricos incluyendo años en 0 (Canal Endémico)
claves = ["departamento", "codigo_cie10", "diagnostico", "semana_epi"]
matriz_historica = (
    historico.set_index(claves + ["anio_epi"])["casos"]
    .unstack("anio_epi", fill_value=0)
    .reindex(columns=anios_historicos, fill_value=0)
)

umbrales = pd.DataFrame({
    "p25_exito": np.percentile(matriz_historica, 25, axis=1),
    "p50_seguridad": np.percentile(matriz_historica, 50, axis=1),
    "p75_alarma": np.percentile(matriz_historica, 75, axis=1),
}, index=matriz_historica.index).reset_index()

# 5. Cruzar 2026 contra los umbrales históricos y clasificar el estado epidemiológico
canal = pd.merge(
    actual_2026,
    umbrales,
    on=claves,
    how="left"
)

def clasificar_zona(fila):
    if pd.isna(fila["p75_alarma"]):
        return "Sin historial"
    elif fila["casos"] > fila["p75_alarma"]:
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

# 7. Mostrar resumen de clasificación y alertas activas de brote
alertas = canal[(canal["zona_epidemiologica"] == "Brote") & (canal["semana_epi"] >= 44)]
print(f"Tabla 'canal_endemico_2026' guardada en MySQL ({len(canal)} filas).")
print("\n--- DISTRIBUCIÓN POR ZONA EPIDEMIOLÓGICA ---")
print(canal["zona_epidemiologica"].value_counts().to_string())
print("\n--- ALERTAS DE BROTE DETECTADAS (SEMANAS 44 A 49 DE 2026) ---")
print(alertas[["departamento", "codigo_cie10", "diagnostico", "semana_epi", "casos", "p75_alarma"]].to_string(index=False))