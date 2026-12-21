"""Agrega a la cola los videos terminados de la fábrica y los sube a GitHub (release «videos»).

  python3 agregar_videos.py              -> agrega los nuevos, sube sus MP4 y hace push
  python3 agregar_videos.py --sin-github -> solo actualiza cola.json y el calendario
  python3 agregar_videos.py --resubir SLUG -> vuelve a subir el MP4 de un video (si lo rehiciste)
"""
import json
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
FABRICA = AQUI.parent / "fabrica"
COLA = AQUI / "cola.json"
CAL = AQUI / "calendario-youtube.md"
# Los primeros videos (estilo viejo o con pantallas de texto) empiezan en pausa.
PAUSADOS = {"ventanas-avion", "punto-ciego", "voz-grabada", "hotel-infinito", "infinitos-grandes", "nunca-tocado", "cabeza-pies", "baraja"}
HORA = (18, 17)  # hora local de publicación (la misma del cron)
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]


def sh(*a: str, ok: bool = False) -> subprocess.CompletedProcess:
    r = subprocess.run(a, cwd=AQUI, capture_output=True, text=True)
    if r.returncode and not ok:
        raise SystemExit(f"Falló: {' '.join(a)}\n{r.stderr}")
    return r


def mp4(slug: str) -> Path:
    return FABRICA / "salida" / slug / f"{slug}.mp4"


def entrada(slug: str) -> dict:
    g = json.loads((FABRICA / "guiones" / f"{slug}.json").read_text(encoding="utf-8"))
    post = FABRICA / "salida" / slug / "post.txt"
    return {"slug": slug, "titulo": g["titulo"], "descripcion": post.read_text(encoding="utf-8").strip() if post.exists() else g.get("post", ""),
            "pausado": slug in PAUSADOS, "instagram": None, "youtube": None}


def calendario(c: dict) -> None:
    ahora = datetime.now()
    dia = ahora.replace(hour=HORA[0], minute=HORA[1], second=0, microsecond=0)
    if ahora >= dia:
        dia += timedelta(days=1)
    lineas = ["# Calendario para programar en YouTube Studio", "",
              "Mientras Google aprueba la auditoría de la API, programa estos Shorts a mano en YouTube Studio",
              "(Crear → Subir videos → Visibilidad → Programar). Son los mismos días y la misma hora que Instagram.", ""]
    for v in c["videos"]:
        if v.get("pausado") or v.get("youtube"):
            continue
        if v.get("instagram"):
            continue
        lineas += [f"## {DIAS[dia.weekday()]} {dia:%d/%m/%Y} · {dia.hour - 12 if dia.hour > 12 else dia.hour}:{dia:%M} p. m.", "",
                   f"- **Archivo:** `Videos finales` → «{v['titulo']}»",
                   f"- **Título:** {v['titulo'][:90]} #shorts", "- **Descripción:**", "", "```", v["descripcion"], "```", ""]
        dia += timedelta(days=1)
    CAL.write_text("\n".join(lineas), encoding="utf-8")


def main() -> None:
    a = sys.argv[1:]
    sin_gh = "--sin-github" in a
    c = json.loads(COLA.read_text(encoding="utf-8")) if COLA.exists() else {"videos": []}
    ya = {v["slug"] for v in c["videos"]}
    orden = json.loads((FABRICA / "orden-videos.json").read_text(encoding="utf-8"))
    nuevos = [s for s in orden if s not in ya and mp4(s).exists()]
    activos = [entrada(s) for s in nuevos if s not in PAUSADOS]
    pausados = [entrada(s) for s in nuevos if s in PAUSADOS]
    # los activos nuevos van antes que los pausados
    idx = next((i for i, v in enumerate(c["videos"]) if v.get("pausado")), len(c["videos"]))
    c["videos"][idx:idx] = activos
    c["videos"] += pausados
    COLA.write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    calendario(c)
    print(f"Cola: {len(c['videos'])} videos ({sum(1 for v in c['videos'] if not v.get('pausado'))} activos). Nuevos: {len(nuevos)}")
    if sin_gh:
        return
    if sh("gh", "release", "view", "videos", ok=True).returncode:
        sh("gh", "release", "create", "videos", "--title", "Videos", "--notes", "Archivos de los videos que se publican. No borrar.")
    subir = nuevos + ([a[a.index("--resubir") + 1]] if "--resubir" in a else [])
    for s in subir:
        print("  subiendo", s)
        sh("gh", "release", "upload", "videos", str(mp4(s)), "--clobber")
    sh("git", "add", "cola.json", "calendario-youtube.md")
    if sh("git", "diff", "--cached", "--quiet", ok=True).returncode:
        sh("git", "commit", "-m", f"Cola: {len(nuevos)} videos nuevos")
    sh("git", "pull", "--rebase", "-q")
    sh("git", "push", "-q")
    print("Listo: cola y videos en GitHub.")


if __name__ == "__main__":
    main()
