"""Conecta tu canal de YouTube una sola vez y guarda las claves como secretos de GitHub.

  .venv/bin/python autorizar_youtube.py ruta/al/client_secret.json
Abre el navegador para que inicies sesión. Las claves nunca se imprimen: van directo a GitHub.
"""
import json
import subprocess
import sys

from google_auth_oauthlib.flow import InstalledAppFlow

if len(sys.argv) < 2:
    raise SystemExit(__doc__)
flujo = InstalledAppFlow.from_client_secrets_file(sys.argv[1], scopes=["https://www.googleapis.com/auth/youtube.upload"])
cred = flujo.run_local_server(port=0, prompt="consent", access_type="offline")
datos = json.load(open(sys.argv[1]))
cli = datos.get("installed") or datos.get("web")
for nombre, valor in (("YT_CLIENT_ID", cli["client_id"]), ("YT_CLIENT_SECRET", cli["client_secret"]), ("YT_REFRESH_TOKEN", cred.refresh_token)):
    subprocess.run(["gh", "secret", "set", nombre], input=valor, text=True, check=True)
print("YouTube conectado: las claves quedaron guardadas en GitHub.")
