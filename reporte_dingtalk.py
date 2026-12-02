import os
import time
import hmac
import hashlib
import base64
import urllib.parse
import requests
import pandas as pd
from datetime import datetime

# 1. Obtener las llaves de GitHub Secrets
webhook = os.environ.get('WEBHOOK')
secret = os.environ.get('SECRET')

# 2. Leer tu archivo CSV
try:
    df = pd.read_csv('datos.csv') 
except Exception as e:
    print(f"Error leyendo el CSV: {e}")
    exit(1)

# 3. Calcular métricas de forma segura (sin importar cómo se llamen las columnas)
total_eventos = len(df)

# Buscamos la columna de downtime (puede llamarse Downtime, Downtime(min), etc.)
col_downtime = next((col for col in df.columns if 'downtime' in col.lower()), None)
total_dt = df[col_downtime].sum() if col_downtime else 0

# Buscamos la columna de máquina
col_maquina = next((col for col in df.columns if 'machine' in col.lower() or 'maquina' in col.lower()), None)
maquina_top = df[col_maquina].mode()[0] if col_maquina and not df[col_maquina].empty else "N/A"

# 4. Armar el mensaje (Formato Markdown para DingTalk)
texto = f"""### 📊 Reporte de Downtime (Stamping)
**Fecha de análisis:** {datetime.now().strftime('%Y-%m-%d')}
---
* **Total Downtime:** {total_dt} min
* **Eventos registrados:** {total_eventos}
* **Máquina más frecuente:** {maquina_top}
---
**🔗 Ver dashboard completo:**
[Click aquí para analizar](https://cj2715.github.io/stamping-dashboard/dashboard.html)
"""

payload = {
    "msgtype": "markdown",
    "markdown": {
        "title": "Reporte Stamping",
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
