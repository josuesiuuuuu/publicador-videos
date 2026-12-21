# Publicador automático: Instagram Reels + YouTube Shorts

Todos los días a las **6:17 p. m.** (hora de El Salvador), GitHub publica el siguiente video de la cola en Instagram con su descripción y hashtags. Corre en la nube: **no hace falta que tu Mac esté encendida**. No gasta tokens de Claude ni créditos de ElevenLabs (esos solo se usan para *hacer* videos nuevos). GitHub Actions es gratis en un repositorio público.

## Cómo funciona

1. `cola.json` es la lista de videos en orden. Cada día se publica el primero que no esté publicado ni en pausa.
2. Los MP4 viven en GitHub (release «videos»). Para Instagram, el video se pone un momento en un enlace público (GitHub Pages), Instagram lo descarga y lo publica.
3. Lo publicado se anota en `cola.json` con su enlace, así nunca se repite.
4. Cuando la fábrica termina un video nuevo (`hacer.sh`), lo agrega sola al final de la cola.

Ahora hay **14 videos activos** (del 09 «Una hoja doblada 42 veces» al 22 «Todo lo que ves es el pasado»): dos semanas de publicaciones. Los 8 primeros (estilo viejo o con pantallas de texto) están **en pausa**; para activarlos, cambia `"pausado": true` a `false` en `cola.json` (o pídeselo a Claude).

---

## Paso 1 · Entra a GitHub (tú, 3 min)

1. Si no tienes cuenta, créala en https://github.com/signup.
2. En la Terminal escribe `gh auth login` y elige: **GitHub.com** → **HTTPS** → **Login with a web browser**. Copia el código que te da y pégalo en la página que se abre.
3. Avísale a Claude: él crea el repositorio, sube los videos y activa el horario.

## Paso 2 · Conecta Instagram (tú, 10 min)

1. **Cuenta profesional.** En la app de Instagram: Configuración → Tipo de cuenta y herramientas → Cambiar a cuenta profesional → **Creador**.
2. **Crea la app de Meta.** Entra a https://developers.facebook.com/apps → **Crear app** → caso de uso **"Administrar mensajes y contenido en Instagram"** → ponle un nombre (p. ej. "Publicador") → Crear.
3. **Genera el token.** Dentro de la app: Instagram → **Configuración de la API con inicio de sesión de Instagram** → *Generar tokens de acceso* → **Agregar cuenta** → inicia sesión con tu Instagram y acepta los permisos.
   - Si te pide aceptar una invitación de evaluador: en Instagram, Configuración → Apps y sitios web → **Invitaciones de evaluador** → Aceptar, y vuelve a generar el token.
4. **Guárdalo en GitHub (nunca lo pegues en el chat).** Copia el token y en la Terminal escribe (cambia `TU_USUARIO`):
   ```
   gh secret set IG_TOKEN --repo josuesiuuuuu/publicador-videos
   ```
   Pega el token cuando lo pida (no se ve al pegarlo) y da Enter.

## Paso 3 · Llave para renovar el token solo (tú, 2 min)

El token de Instagram dura 60 días; el publicador lo renueva cada lunes, y para eso necesita permiso de guardar secretos.

1. Entra a https://github.com/settings/personal-access-tokens/new
2. Nombre: "renovar token". Expiración: **1 año**. Repository access: **Only select repositories** → `publicador-videos`.
3. Permissions → Repository permissions → **Secrets: Read and write** → Generate token.
4. En la Terminal: `gh secret set GH_PAT --repo josuesiuuuuu/publicador-videos` y pega la llave.

## Paso 4 · Prueba

Avísale a Claude y él lanza una **prueba**: Instagram procesa el video completo pero **no lo publica**. Si sale bien, desde ese día se publica solo a las 6:17 p. m. También puedes lanzarla tú: GitHub → tu repositorio → Actions → *Publicar el video del día* → Run workflow (con "Solo probar" marcado).

---

## YouTube Shorts

**Por qué no es automático todavía:** Google deja **privados** todos los videos que sube un proyecto nuevo de su API, hasta que pasa una auditoría (un formulario; puede tardar semanas).

**Mientras tanto (15 min, una sola vez):** abre `calendario-youtube.md` y programa esos Shorts en YouTube Studio (Crear → Subir videos → Visibilidad → **Programar**). Trae día, hora, título y descripción de cada uno, iguales a Instagram.

**Para dejarlo automático:**
1. https://console.cloud.google.com → **Nuevo proyecto** ("Publicador").
2. APIs y servicios → Biblioteca → **YouTube Data API v3** → Habilitar.
3. Pantalla de consentimiento de OAuth → **Externo** → llena nombre y tu correo → en "Público", **Publicar app** (si se queda "En prueba", la conexión caduca cada 7 días).
4. Credenciales → Crear credenciales → **ID de cliente de OAuth** → tipo **App de escritorio** → Descargar el JSON.
5. En la Terminal:
   ```
   cd "$HOME/Desktop/AI VIDEOs/publicador"
   .venv/bin/python autorizar_youtube.py ~/Downloads/client_secret_XXXX.json
   ```
   Se abre el navegador: entra con la cuenta de tu canal y acepta (Google avisará que la app no está verificada: "Configuración avanzada" → continuar; la app es tuya). Las claves se guardan solas en GitHub.
6. Pide la auditoría: https://support.google.com/youtube/contact/yt_api_form
7. Cuando la aprueben, avísale a Claude: marca como hechos los Shorts que ya programaste a mano y enciende YouTube (`gh variable set YOUTUBE_ACTIVO --body 1`).

---

## Cosas útiles

- **Cambiar la hora:** en `.github/workflows/publicar.yml`, la línea `cron` (está en hora UTC: tu hora + 6).
- **Saltar o pausar un video:** `"pausado": true` en `cola.json`.
- **Ver qué se publicó:** cada video en `cola.json` guarda su enlace de Instagram y YouTube; en GitHub → Actions ves cada día si salió bien.
- **Si un día falla** (token vencido, Instagram caído), GitHub te manda un correo y al día siguiente lo vuelve a intentar con el mismo video.
- El repositorio es público para que el enlace del video funcione gratis: cualquiera que lo encuentre podría ver los videos antes de que salgan. Las claves **no** están ahí: viven en los secretos de GitHub.
