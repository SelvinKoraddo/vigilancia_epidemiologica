import glob
import os
from urllib.parse import quote_plus
import numpy as np
import pandas as pd
import pymysql
from sqlalchemy import create_engine

# Configuración de conexión a MySQL 
DB_USER = "user"
DB_PASS = "password"
DB_HOST = "localhost"
DB_PORT = 3306
DB_NAME = "vigilancia_hospitalaria"

os.makedirs("data_clean", exist_ok=True)

# 1. Consolidar los 3 archivos CSV en un solo DataFrame
archivos = glob.glob("data_raw/*.csv")
df = pd.concat([pd.read_csv(f) for f in archivos], ignore_index=True)
registros_iniciales = len(df)

# 2. Eliminar registros duplicados por ID de consulta
df = df.drop_duplicates(subset=["id_consulta"], keep="first").copy()

# 3. Estandarizar fechas mezcladas y extraer Año/Semana Epidemiológica
df["fecha_ingreso"] = pd.to_datetime(df["fecha_ingreso"], format="mixed", dayfirst=True)
iso_cal = df["fecha_ingreso"].dt.isocalendar()
df["anio_epi"] = iso_cal.year.astype(int)
df["semana_epi"] = iso_cal.week.astype(int)

# 4. Normalizar texto de diagnósticos e imputar códigos CIE-10 faltantes
df["diagnostico"] = df["diagnostico"].str.strip().str.capitalize()
catalogo_cie10 = {
    "Dengue sin signos de alarma": "A90",
    "Dengue grave": "A91",
    "Neumonía, no especificada": "J18.9",
    "Diarrea y gastroenteritis": "A09",
    "Infección aguda de vías respiratorias": "J06.9"
}
# Sobrescribe tanto nulos como códigos cruzados/erróneos
df["codigo_cie10"] = df["diagnostico"].map(catalogo_cie10).fillna(df["codigo_cie10"])

# Verificación rápida: cada diagnóstico debe tener un único código CIE-10
print(df.groupby(["codigo_cie10", "diagnostico"]).size())

# 5. Estandarizar sexo y depurar edades inválidas
mapa_sexo = {"M": "Masculino", "Masculino": "Masculino", "F": "Femenino", "femenino": "Femenino"}
df["sexo"] = df["sexo"].map(mapa_sexo).fillna("No especificado")

df.loc[(df["edad"] < 0) | (df["edad"] > 115), "edad"] = np.nan
df["grupo_etario"] = pd.cut(
    df["edad"],
    bins=[-1, 4, 14, 49, 64, 120],
    labels=["0-4 años", "5-14 años", "15-49 años", "50-64 años", "65+ años"]
).astype(str).replace("nan", "Sin dato")

# 6. Exportar respaldo CSV y cargar en MySQL
df.to_csv("data_clean/consultas_consolidadas.csv", index=False, encoding="utf-8")

conn = pymysql.connect(host=DB_HOST, user=DB_USER, password=DB_PASS, port=DB_PORT)
with conn.cursor() as cursor:
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
conn.close()

engine = create_engine(f"mysql+pymysql://{DB_USER}:{quote_plus(DB_PASS)}@{DB_HOST}:{DB_PORT}/{DB_NAME}")
df.to_sql("consultas", con=engine, if_exists="replace", index=False, chunksize=5000)

print(f"Registros crudos leídos: {registros_iniciales}")
print(f"Duplicados eliminados: {registros_iniciales - len(df)}")
print(f"Registros limpios cargados en MySQL ({DB_NAME}.consultas): {len(df)}")