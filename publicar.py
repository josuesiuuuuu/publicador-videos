"""Publica el siguiente video de la cola en Instagram (Reels) y, si está activo, en YouTube Shorts.

Lo ejecuta GitHub Actions todos los días (ver .github/workflows/publicar.yml).
  python publicar.py siguiente               -> imprime el slug del próximo video (o nada)
  python publicar.py instagram SLUG URL [--prueba]
  python publicar.py youtube SLUG ARCHIVO [--prueba]
  python publicar.py renovar-token           -> imprime el token de Instagram renovado (60 días)
Secretos (variables de entorno): IG_TOKEN, YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

COLA = Path(__file__).resolve().parent / "cola.json"
IG = "https://graph.instagram.com/v27.0"


def leer() -> dict:
    return json.loads(COLA.read_text(encoding="utf-8"))


def guardar(c: dict) -> None:
    COLA.write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def youtube_activo() -> bool:
    return os.environ.get("YOUTUBE_ACTIVO", "0") == "1"


def pendiente(v: dict) -> bool:
    if v.get("pausado"):
        return False
    return not v.get("instagram") or (youtube_activo() and not v.get("youtube"))


def http(metodo: str, url: str, datos: dict | None = None) -> dict:
    cuerpo = urllib.parse.urlencode(datos).encode() if datos else None
    req = urllib.request.Request(url, data=cuerpo, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        texto = e.read().decode(errors="replace")
        # nunca imprimir el token
        tok = os.environ.get("IG_TOKEN", "")
        raise SystemExit(f"Error {e.code} de la API: {texto.replace(tok, '***') if tok else texto}")


def video(c: dict, slug: str) -> dict:
    for v in c["videos"]:
        if v["slug"] == slug:
            return v
    raise SystemExit(f"No está en la cola: {slug}")


def ahora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def cmd_siguiente() -> None:
    for v in leer()["videos"]:
        if pendiente(v):
            print(v["slug"])
            return


def cmd_instagram(slug: str, url: str, prueba: bool) -> None:
    c = leer()
    v = video(c, slug)
    if v.get("instagram"):
        print("Instagram: ya estaba publicado.")
        return
    tok = os.environ["IG_TOKEN"]
    yo = http("GET", f"{IG}/me?" + urllib.parse.urlencode({"fields": "user_id,username", "access_token": tok}))
    uid = yo["user_id"]
    print(f"Cuenta de Instagram: @{yo.get('username')}")
    cont = http("POST", f"{IG}/{uid}/media", {"media_type": "REELS", "video_url": url, "caption": v["descripcion"], "access_token": tok})
    cid = cont["id"]
    estado = ""
    for _ in range(60):  # hasta ~15 min
        time.sleep(15)
        estado = http("GET", f"{IG}/{cid}?" + urllib.parse.urlencode({"fields": "status_code,status", "access_token": tok}))
        print("  procesando:", estado.get("status_code"))
        if estado.get("status_code") in ("FINISHED", "ERROR", "EXPIRED"):
            break
    if estado.get("status_code") != "FINISHED":
        raise SystemExit(f"Instagram no pudo procesar el video: {estado}")
    if prueba:
        print("PRUEBA: el video se procesó bien en Instagram, pero no se publicó.")
        return
    pub = http("POST", f"{IG}/{uid}/media_publish", {"creation_id": cid, "access_token": tok})
    info = http("GET", f"{IG}/{pub['id']}?" + urllib.parse.urlencode({"fields": "permalink", "access_token": tok}))
    v["instagram"] = {"id": pub["id"], "enlace": info.get("permalink"), "fecha": ahora()}
    guardar(c)
    print("Instagram publicado:", info.get("permalink"))


def cmd_youtube(slug: str, archivo: str, prueba: bool) -> None:
    c = leer()
    v = video(c, slug)
    if v.get("youtube"):
        print("YouTube: ya estaba publicado.")
        return
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    cred = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], token_uri="https://oauth2.googleapis.com/token",
                       client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"],
                       scopes=["https://www.googleapis.com/auth/youtube.upload"])
    yt = build("youtube", "v3", credentials=cred, cache_discovery=False)
    titulo = v["titulo"][:90] + " #shorts"
    if prueba:
        cred.refresh(__import__("google.auth.transport.requests", fromlist=["Request"]).Request())
        print(f"PRUEBA: la cuenta de YouTube responde. Subiría «{titulo}».")
        return
    cuerpo = {
        "snippet": {"title": titulo, "description": v["descripcion"], "categoryId": "27", "defaultLanguage": "es", "defaultAudioLanguage": "es"},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
    }
    req = yt.videos().insert(part="snippet,status", body=cuerpo, media_body=MediaFileUpload(archivo, mimetype="video/mp4", chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    v["youtube"] = {"id": resp["id"], "enlace": f"https://youtube.com/shorts/{resp['id']}", "fecha": ahora(), "privacidad": resp.get("status", {}).get("privacyStatus")}
    guardar(c)
    print("YouTube publicado:", v["youtube"]["enlace"], "| privacidad:", v["youtube"]["privacidad"])


def cmd_renovar() -> None:
    r = http("GET", "https://graph.instagram.com/refresh_access_token?" + urllib.parse.urlencode({"grant_type": "ig_refresh_token", "access_token": os.environ["IG_TOKEN"]}))
    sys.stdout.write(r["access_token"])


if __name__ == "__main__":
    a = sys.argv[1:]
    prueba = "--prueba" in a
    a = [x for x in a if x != "--prueba"]
    if not a:
        raise SystemExit(__doc__)
    if a[0] == "siguiente":
        cmd_siguiente()
    elif a[0] == "instagram":
        cmd_instagram(a[1], a[2], prueba)
    elif a[0] == "youtube":
        cmd_youtube(a[1], a[2], prueba)
    elif a[0] == "renovar-token":
        cmd_renovar()
    else:
        raise SystemExit(__doc__)
