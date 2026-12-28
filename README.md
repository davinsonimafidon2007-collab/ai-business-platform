> ⚠️ **AVISO OFICIAL — USO PERSONAL / SIN LOGIN**: esta aplicación es de **uso personal** y **NO requiere ni admite login de ningún tipo** (ni usuario, ni contraseña, ni OAuth, ni API key). Lee [`AGENTS.md`](./AGENTS.md) antes de tocar el código. La auth está desactivada con `AUTH_DISABLED=true` (el admin es un usuario local fijo). `APP_MODE=personal` no desactiva auth. **No agregues mecanismos de autenticación.**

# AI Business Platform

Plataforma de inteligencia de negocio para vehículos, para uso personal (**sin
login**), búsqueda en tiempo real, oportunidades de compra y análisis de costes
de importación.

## 🚀 Tecnologías

- **Frontend**: Next.js 15, React 19, TypeScript, Tailwind CSS, Zustand
- **Backend**: Python 3.13, FastAPI, SQLAlchemy, Alembic, PostgreSQL, Redis
- **Mobile**: Capacitor 6 (Android/iOS)
- **Testing**: Vitest (unit), Playwright (E2E), pytest (backend)
- **DevOps**: Docker Compose, GitHub Actions

## 📦 Requisitos

- Node.js 22.x (la versión usada por CI)
- Python 3.13.x
- Docker y Docker Compose
- Git

## 🔧 Instalación y despliegue

### 1. Clonar el repositorio
```bash
git clone https://github.com/davinsonimafidon2007-collab/ai-business-platform.git
cd ai-business-platform
```

### 2. Configurar variables de entorno
```bash
cp .env.example .env
# Genera una clave local y copia el resultado en JWT_SECRET_KEY dentro de .env:
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Para el uso personal sin login, configura también en `.env`:

```env
AUTH_DISABLED=true
NEXT_PUBLIC_AUTH_DISABLED=true
```

No hacen falta credenciales de Google/OAuth. El modo sin login es solo para
uso local: quien pueda alcanzar la aplicación tendrá acceso de administrador.
El archivo `.env.personal.example` es una plantilla de despliegue en VPS, no
una plantilla para desarrollo local.

Si ejecutas el frontend fuera de Docker, Next.js no lee el `.env` de la raíz.
Crea `frontend/.env.local` con:

```env
NEXT_PUBLIC_AUTH_DISABLED=true
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### 3. Levantar con Docker Compose (recomendado)
```bash
docker compose up -d
```
- Frontend: http://localhost:3001
- Backend API: http://localhost:8001
- PostgreSQL: localhost:5433
- Redis: localhost:6380

### 4. Desarrollo local (sin Docker)
#### Backend
```bash
uv sync --group dev
uvicorn app.main:app --reload
```

#### Frontend
```bash
cd frontend
npm ci
npm run dev
```

## 🧪 Tests

### Frontend
```bash
cd frontend
npm run test:run       # unit tests (Vitest)
npm run test:coverage  # cobertura: 85% stmts/functions/lines, 80% branches
npm run test:e2e:web   # Playwright E2E (requiere servicios levantados)
npm run test:e2e       # Maestro E2E para móvil
```

### Backend
```bash
uv run pytest tests/ -v
uv run pytest tests/ --cov=app --cov-report=term  # con cobertura
```

### Release check
```bash
uv run python scripts/release_check.py
```

## 📊 Estado del proyecto

| Área | Cobertura | Estado |
| :--- | :--- | :--- |
| Frontend | 86.97% stmts, 83.23% branches, 88.23% funcs, 89.59% lines | 257 tests pasaron localmente en Node 22 |
| Backend | Gate ≥70% en módulos críticos | CI incluye tests unitarios e integración |
| Android | AAB v1.0.0 publicado | Smoke móvil pasó en el último CI registrado |
| Despliegue VPS | No confirmado | Último intento registrado falló por secrets de VPS ausentes |

Último CI remoto registrado: 5 de septiembre de 2026; pasó para `main`.
La cobertura local se ejecutó el 28 de diciembre de 2026 con Node 22.

### Flujo de compra e importación: alcance actual

- **Búsqueda por capital total**: reserva configurable (15% por defecto), tope de
  compra calculado con el perfil de costes, filtros de vehículo/proveedor y
  candidatos ordenados por beneficio neto ajustado a riesgo y calidad de datos.
- **Negociación e inspección**: la ficha prepara un primer mensaje ES/DE para el
  vendedor; la inspección existente ofrece checklist, fotos y guion presencial.
- **Límites importantes**: proveedores pueden bloquear o limitar anuncios; los
  comparables, impuestos, reparaciones y transporte son estimaciones, no una
  promesa de rentabilidad. La IA visual depende de credenciales y las fotos no
  sustituyen una inspección mecánica, diagnóstico OBD ni verificación del VIN.
  La cita, compra, importación efectiva, publicación y beneficio real aún
  requieren pasos manuales y validación humana.

## 🤝 Contribuir

Lee [CONTRIBUTING.md](./CONTRIBUTING.md) para guías de estilo, flujo de trabajo y cómo reportar issues.

## 📄 Licencia

MIT (o la que tengas definida).
﻿# AI Business Platform...
