import os
from urllib.parse import quote_plus
import matplotlib.pyplot as plt
import pandas as pd
from fpdf import FPDF
from sqlalchemy import create_engine

# Configuración de conexión a MySQL
DB_USER = "user"
DB_PASS = "password"
DB_HOST = "localhost"
DB_PORT = 3306
DB_NAME = "vigilancia_hospitalaria"

os.makedirs("reportes", exist_ok=True)
engine = create_engine(f"mysql+pymysql://{DB_USER}:{quote_plus(DB_PASS)}@{DB_HOST}:{DB_PORT}/{DB_NAME}")

# 1. Consultar datos del canal endémico (hasta semana 48 cerrada)
df_canal = pd.read_sql("SELECT * FROM canal_endemico_2026 WHERE semana_epi <= 48", con=engine)
total_consultas = pd.read_sql("SELECT COUNT(*) AS total FROM consultas WHERE anio_epi = 2026", con=engine)["total"][0]

# 2. Generar gráfico del Canal Endémico para Dengue (A90) en San Salvador
dengue_ss = df_canal[(df_canal["departamento"] == "San Salvador") & (df_canal["codigo_cie10"] == "A90")].sort_values("semana_epi")

plt.figure(figsize=(10, 4.2))
semanas = dengue_ss["semana_epi"]
plt.fill_between(semanas, 0, dengue_ss["p25_exito"], color="#a8e6cf", label="Zona de Éxito (<= P25)")
plt.fill_between(semanas, dengue_ss["p25_exito"], dengue_ss["p50_seguridad"], color="#ffd3b6", label="Zona de Seguridad (P26-P50)")
plt.fill_between(semanas, dengue_ss["p50_seguridad"], dengue_ss["p75_alarma"], color="#ffaaa5", label="Zona de Alarma (P51-P75)")
plt.plot(semanas, dengue_ss["casos"], color="#1d3557", linewidth=2.2, marker="o", markersize=4, label="Casos 2026")

plt.title("Canal Endémico 2026: Dengue sin signos de alarma (CIE-10: A90) - San Salvador", fontsize=11, fontweight="bold")
plt.xlabel("Semana Epidemiológica")
plt.ylabel("Número de Casos")
plt.legend(loc="upper left", fontsize=8.5)
plt.grid(axis="y", linestyle="--", alpha=0.4)
grafico_path = "reportes/canal_dengue_ss.png"
plt.savefig(grafico_path, dpi=150, bbox_inches="tight")
plt.close()

# 3. Filtrar alertas de la Semana Epidemiológica 48 para la tabla resumen
alertas_se48 = df_canal[(df_canal["semana_epi"] == 48) & (df_canal["zona_epidemiologica"].isin(["Brote", "Alarma"]))].sort_values("casos", ascending=False)

# 4. Construir el Boletín Epidemiológico en PDF
pdf = FPDF()
pdf.set_auto_page_break(auto=True, margin=15)
pdf.add_page()

# Encabezado institucional
pdf.set_fill_color(29, 53, 87)
pdf.rect(0, 0, 210, 28, "F")
pdf.set_text_color(255, 255, 255)
pdf.set_font("Helvetica", "B", 14)
pdf.set_xy(10, 7)
pdf.cell(0, 7, "RED NACIONAL DE HOSPITALES - VIGILANCIA EPIDEMIOLÓGICA", ln=True)
pdf.set_font("Helvetica", "", 10)
pdf.set_x(10)
pdf.cell(0, 6, "Boletín Epidemiológico Automatizado | Semana Epidemiológica 48 - Año 2026", ln=True)

# Resumen ejecutivo
pdf.set_text_color(30, 30, 30)
pdf.set_xy(10, 34)
pdf.set_font("Helvetica", "B", 11)
pdf.cell(0, 7, "1. Resumen Situacional", ln=True)
pdf.set_font("Helvetica", "", 9.5)
pdf.multi_cell(
    0, 5.5,
    f"Durante el año 2026 se han procesado {total_consultas:,} atenciones hospitalarias consolidadas. "
    f"En la Semana Epidemiológica 48 se identificaron {len(alertas_se48)} eventos en zona de Alarma o Brote, "
    "destacando un incremento sostenido de casos de Dengue (A90) en San Salvador por encima del percentil 75 histórico."
)

# Insertar gráfico
pdf.ln(3)
pdf.set_font("Helvetica", "B", 11)
pdf.cell(0, 7, "2. Comportamiento del Canal Endémico (Evento Prioritario)", ln=True)
pdf.image(grafico_path, x=10, w=190)

# Tabla de alertas activas
pdf.ln(4)
pdf.set_font("Helvetica", "B", 11)
pdf.cell(0, 7, "3. Alertas Epidemiológicas Activas (Semana 48)", ln=True)

pdf.set_fill_color(230, 236, 245)
pdf.set_font("Helvetica", "B", 8.5)
anchos = [35, 20, 70, 20, 25, 20]
headers = ["Departamento", "CIE-10", "Diagnóstico", "Casos", "Umbral P75", "Estado"]
for w, h in zip(anchos, headers):
    pdf.cell(w, 7, h, border=1, fill=True, align="C")
pdf.ln()

pdf.set_font("Helvetica", "", 8.5)
for _, fila in alertas_se48.iterrows():
    pdf.cell(anchos[0], 6.5, str(fila["departamento"]), border=1)
    pdf.cell(anchos[1], 6.5, str(fila["codigo_cie10"]), border=1, align="C")
    pdf.cell(anchos[2], 6.5, str(fila["diagnostico"])[:42], border=1)
    pdf.cell(anchos[3], 6.5, str(int(fila["casos"])), border=1, align="C")
    pdf.cell(anchos[4], 6.5, f"{fila['p75_alarma']:.1f}", border=1, align="C")
    pdf.cell(anchos[5], 6.5, str(fila["zona_epidemiologica"]).upper(), border=1, align="C")
    pdf.ln()

salida_pdf = "reportes/Boletin_Epidemiologico_SE48_2026.pdf"
pdf.output(salida_pdf)
print(f"Boletín generado exitosamente en: {salida_pdf}")