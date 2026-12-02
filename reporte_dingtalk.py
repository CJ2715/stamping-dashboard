import os
import time
import hmac
import hashlib
import base64
import urllib.parse
import requests
import pandas as pd
from datetime import datetime, timedelta

# 1. Obtener las llaves de GitHub Secrets
webhook = os.environ.get('WEBHOOK')
secret = os.environ.get('SECRET')

# 2. Leer tu archivo CSV (asegúrate de que se llame así en tu repo)
try:
    # Ajusta el nombre si tu archivo se llama distinto (ej. 'datos.csv')
    df = pd.read_csv('datos.csv') 
except Exception as e:
    print(f"Error leyendo el CSV: {e}")
    exit(1)

# 3. Calcular datos de la semana actual (últimos 7 días)
hoy = datetime.now()
hace_7_dias = hoy - timedelta(days=7)
df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
df_semana = df[df['Date'] >= hace_7_dias]

# Calcular métricas
total_dt = df_semana['Downtime(min)'].sum()
eventos = len(df_semana)
maquina_top = df_semana.groupby('Machine')['Downtime(min)'].sum().idxmax() if eventos > 0 else "N/A"

# 4. Armar el mensaje (Formato Markdown para DingTalk)
texto = f"""### 📊 Reporte Semanal de Downtime
**Fecha de análisis:** {hoy.strftime('%Y-%m-%d')}
**Periodo:** Últimos 7 días
---
* **Total Downtime:** {total_dt} min
* **Eventos registrados:** {eventos}
* **Máquina con más fallas:** {maquina_top}
---
**🔗 Ver dashboard completo:**
[Click aquí para analizar](https://cj2715.github.io/stamping-dashboard/dashboard.html)
"""

payload = {
    "msgtype": "markdown",
    "markdown": {
        "title": "Reporte Semanal Stamping",
        "text": texto
    }
}

# 5. Firma de seguridad (Obligatorio para DingTalk)
timestamp = str(round(time.time() * 1000))
string_to_sign = f'{timestamp}\n{secret}'
hmac_code = hmac.new(secret.encode(), string_to_sign.encode(), digestmod=hashlib.sha256).digest()
sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
url_final = f"{webhook}&timestamp={timestamp}&sign={sign}"

# 6. Enviar a DingTalk
headers = {'Content-Type': 'application/json'}
response = requests.post(url_final, data=__import__('json').dumps(payload), headers=headers)

if response.status_code == 200:
    print("¡Reporte enviado con éxito a DingTalk!")
else:
    print(f"Error al enviar: {response.text}")
