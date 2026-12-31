# Uso local sin VPS — AI Business Platform

**Decisión de producto (2026-12-31):** la app se usa en local con el portátil.
No hace falta VPS, dominio, Caddy ni secrets de servidor. El despliegue VPS
(P007) está descartado.

## Arquitectura local

```
Tu portátil                              Tu móvil (iPhone/Android)
─────────────                            ────────────────────────
Backend (FastAPI, :8000/8001)  ──▶  WiFi local ──▶  Safari / Chrome
Frontend (Next.js, :3001)      ──▶  misma LAN    ──▶  http://<IP-LAN>:3001
PostgreSQL + Redis (solo backend)
```

Ambos dispositivos deben estar en la **misma red WiFi** y el portátil debe
estar encendido con los servicios levantados.

## 1. Levantar el backend en el portátil

```bash
# En la raíz del repo
uv sync --group dev
uvicorn app.main:app --host 0.0.0.0 --reload
```

El `--host 0.0.0.0` es importante: permite que otros dispositivos de la LAN
alcancen la API.

Variables mínimas en `.env` (copia de `.env.example`):

```env
ENVIRONMENT=development
AUTH_DISABLED=true
JWT_SECRET_KEY=<32+ caracteres>
NEXT_PUBLIC_API_URL=http://0.0.0.0:8001
```

## 2. Levantar el frontend en el portátil

```bash
cd frontend
npm ci
npm run dev
```

El frontend servirá en `http://localhost:3001`. Desde el móvil, accede a
`http://<IP-LAN-del-portátil>:3001`.

La IP LAN la sacas con:

- Windows: `ipconfig` (busca "Dirección IPv4")
- macOS/Linux: `ipconfig getifaddr en0` o `hostname -I`

En el TODO.md se documentaba `192.168.1.138` como ejemplo.

## 3. Desde el móvil (misma WiFi)

- **iPhone:** abre Safari, ve a `http://<IP-LAN>:3001`, luego
  "Compartir → Añadir a pantalla de inicio" para usarlo como PWA.
- **Android:** abre Chrome, ve a `http://<IP-LAN>:3001`.

El `network_security_config.xml` ya permite cleartext HTTP hacia tu IP LAN.

## 4. Fuera de casa (con el portátil)

Si te llevas el portátil y quieres seguir usando el móvil:

1. Activa un **hotspot WiFi** en el portátil.
2. Conecta el móvil a ese hotspot.
3. Usa la misma IP LAN del portátil (ahora será la del adaptador del hotspot,
   típicamente `192.168.137.1` o similar en Windows).

## 5. Qué NO necesitas

- No necesitas VPS.
- No necesitas dominio ni certificado SSL (Let's Encrypt).
- No necesitas `docker-compose.prod.yml` ni `.env.personal`.
- No necesitas `JWT_SECRET_KEY` de producción (el de desarrollo basta).
- No necesitas `AUTH_DISABLED=false` (modo personal sin login).

## 6. Proveedores de datos disponibles

- **AutoScout24 DE/ES:** fuente primaria, funciona sin proxy desde la mayoría
  de IPs residenciales.
- **coches.net:** proveedor real activo por defecto (`ENABLE_COCHES_NET=true`),
  verificado con captura real (HTTP 200, sin bloqueo Cloudflare desde IP
  residencial). Puede bloquearse si sales desde IP de datacenter.
- **mobile.de:** descartado (403 anti-bot desde datacenter, no soporta búsqueda
  de texto libre). No es necesario para el flujo.
- **OpenClaw:** opcional, no necesario.

## 7. Cuándo SÍ necesitarías VPS

Solo si quieres usar el iPhone desde cualquier sitio **sin** que tu portátil
de casa esté encendido (por ejemplo, desde otra ciudad con 4G). En ese caso
habría que desplegar el backend en un servidor público expuesto a internet.
Eso es opcional y queda fuera del alcance actual.
