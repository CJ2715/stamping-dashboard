import os
import time
import hmac
import hashlib
import base64
import urllib.parse
import requests
import pandas as pd
from datetime import datetime, timedelta

# 1. Obtener las llaves
webhook = os.environ.get('WEBHOOK')
secret = os.environ.get('SECRET')

# 2. Leer el CSV
try:
    df = pd.read_csv('datos.csv') 
except Exception as e:
    print(f"Error leyendo el CSV: {e}")
    exit(1)

# --- FILTRO DE LA SEMANA ANTERIOR ---
# Buscamos la columna de fecha
col_fecha = next((col for col in df.columns if 'date' in col.lower() or 'fecha' in col.lower()), None)

if col_fecha:
    # Convertimos la columna a formato de fecha real
    df[col_fecha] = pd.to_datetime(df[col_fecha], errors='coerce')
    
    # Calculamos las fechas (desde hoy hasta hace 7 días)
    hoy = datetime.now()
    hace_7_dias = hoy - timedelta(days=7)
    
    # Filtramos el DataFrame para quedarnos solo con la última semana
    df_semana = df[(df[col_fecha] >= hace_7_dias) & (df[col_fecha] <= hoy)]
    
    # Si no hay datos en la semana, avisamos y detenemos
    if df_semana.empty:
        print("No hay datos registrados en los últimos 7 días.")
        exit(0)
else:
    # Si no encuentra fecha, analiza todo el archivo
    df_semana = df 
# -----------------------------------

# 3. Análisis de Datos (usando 'df_semana' en lugar de 'df')
total_eventos = len(df_semana)

# Buscar columnas dinámicamente
col_dt = next((col for col in df.columns if 'downtime' in col.lower()), None)
col_maq = next((col for col in df.columns if 'machine' in col.lower() or 'maquina' in col.lower()), None)
col_causa = next((col for col in df.columns if 'immediate' in col.lower() or 'causa' in col.lower()), None)
col_root = next((col for col in df.columns if 'root' in col.lower()), None)

total_dt = df_semana[col_dt].sum() if col_dt else 0

# Calcular Top 3 Máquinas
top_maquinas_txt = "No hay datos"
if col_maq and col_dt:
    top_maq = df_semana.groupby(col_maq)[col_dt].sum().sort_values(ascending=False).head(3)
    top_maquinas_txt = "\n".join([f"  - {maq}: {int(val)} min" for maq, val in top_maq.items()])

# Calcular Top 3 Causas Inmediatas
top_causas_txt = "No hay datos"
if col_causa:
    top_causa = df_semana[col_causa].value_counts().head(3)
    top_causas_txt = "\n".join([f"  - {causa}: {count} veces" for causa, count in top_causa.items()])

# Calcular Top 3 Causas Raíz
top_root_txt = "No hay datos"
if col_root:
    top_root = df_semana[col_root].value_counts().head(3)
    top_root_txt = "\n".join([f"  - {root}: {count} veces" for root, count in top_root.items()])


# 4. Armar el reporte con Insights
texto = f"""### 📊 Reporte SEMANAL de Downtime
**Periodo analizado:** Últimos 7 días
**Total de eventos:** {total_eventos} | **Downtime Total:** {int(total_dt)} min

---
**🔍 INSIGHTS DE LA SEMANA:**
* **Top 3 Máquinas con más paros:**
{top_maquinas_txt}

* **Top 3 Causas Inmediatas:**
{top_causas_txt}

* **Top 3 Causas Raíz:**
{top_root_txt}
---

**🔗 Ver dashboard completo:**
[Click aquí para abrir el dashboard](https://cj2715.github.io/stamping-dashboard/dashboard.html)
"""

# 5. Empaquetar y enviar
payload = {
    "msgtype": "markdown",
    "markdown": {
        "title": "Reporte Semanal Stamping",
        "text": texto
    }
}

# Firma de seguridad DingTalk
timestamp = str(round(time.time() * 1000))
string_to_sign = f'{timestamp}\n{secret}'
hmac_code = hmac.new(secret.encode(), string_to_sign.encode(), digestmod=hashlib.sha256).digest()
sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
url_final = f"{webhook}&timestamp={timestamp}&sign={sign}"

# Enviar a DingTalk
headers = {'Content-Type': 'application/json'}
response = requests.post(url_final, data=__import__('json').dumps(payload), headers=headers)

if response.status_code == 200:
    print("¡Reporte semanal enviado con éxito a DingTalk!")
else:
    print(f"Error al enviar: {response.text}")
