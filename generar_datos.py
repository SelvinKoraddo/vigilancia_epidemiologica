import os
import pandas as pd
import numpy as np

np.random.seed(42)
os.makedirs("data_raw", exist_ok=True)

hospitales = {
    "Hosp_Rosales.csv": ("Hospital Nacional Rosales", "San Salvador"),
    "Hosp_SanJuan.csv": ("Hospital Nacional San Juan de Dios", "Santa Ana"),
    "Hosp_Zacamil.csv": ("Hospital Nacional Zacamil", "San Salvador")
}

diagnosticos = [
    ("A90", "Dengue sin signos de alarma"),
    ("A91", "Dengue grave"),
    ("J18.9", "Neumonía, no especificada"),
    ("A09", "Diarrea y gastroenteritis"),
    ("J06.9", "Infección aguda de vías respiratorias")
]

fechas_base = pd.date_range(start="2022-01-01", end="2026-12-06", freq="D")

for archivo, (nombre_hosp, depto) in hospitales.items():
    n = 15000
    fechas = np.random.choice(fechas_base, size=n)
    
    # Simular un brote de Dengue en noviembre-diciembre 2026 en San Salvador
    indices_brote = np.where((fechas >= np.datetime64("2026-11-01")) & (depto == "San Salvador"))[0]
    
    codigos, nombres_dx = [], []
    for i in range(n):
        if i in indices_brote and np.random.rand() < 0.65:
            cod, dx = ("A90", "Dengue sin signos de alarma")
        else:
            cod, dx = diagnosticos[np.random.randint(0, len(diagnosticos))]
        codigos.append(cod)
        nombres_dx.append(dx)

    prefijo = archivo.split("_")[1][:4].upper()

    df = pd.DataFrame({
        "id_consulta": [f"{prefijo}-{100000+i}" for i in range(n)],
        "hospital": nombre_hosp,
        "departamento": depto,
        "fecha_ingreso": pd.to_datetime(fechas).strftime("%Y-%m-%d"),
        "edad": np.random.randint(0, 95, size=n),
        "sexo": np.random.choice(["M", "F", "Masculino", "femenino", None], size=n, p=[0.4, 0.4, 0.08, 0.08, 0.04]),
        "codigo_cie10": codigos,
        "diagnostico": nombres_dx,
        "servicio": np.random.choice(["Emergencia", "Consulta Externa", "Hospitalización"], size=n, p=[0.45, 0.40, 0.15]),
        "egreso": np.random.choice(["Alta", "Fallecido", "Referido"], size=n, p=[0.94, 0.02, 0.04])
    })

    # Inyectar datos sucios intencionales (duplicados, fechas mezcladas, errores de texto y edades inválidas)
    df = pd.concat([df, df.sample(350)], ignore_index=True)  # Duplicados
    idx_fechas_mal = df.sample(500).index
    df.loc[idx_fechas_mal, "fecha_ingreso"] = pd.to_datetime(df.loc[idx_fechas_mal, "fecha_ingreso"]).dt.strftime("%d/%m/%Y")
    df.loc[df.sample(300).index, "diagnostico"] = "  dengue sin signos de alarma "
    df.loc[df.sample(150).index, "codigo_cie10"] = np.nan
    df.loc[df.sample(80).index, "edad"] = -1

    df.to_csv(f"data_raw/{archivo}", index=False, encoding="utf-8")

print("Archivos generados exitosamente en data_raw/")