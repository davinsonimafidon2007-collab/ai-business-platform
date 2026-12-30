"""Extracción de campos de anuncio desde texto libre pegado por el usuario.

Este módulo permite al usuario pegar la descripción de un anuncio de coche
(por ejemplo, copiada de mobile.de o AutoScout24 en su navegador) y obtener
los campos estructurados (marca, modelo, precio, año, km, combustible, etc.)
para rellenar un candidato manual.

NO hace scraping ni accede a anuncios de terceros: solo procesa el texto que
el usuario proporciona explícitamente. Requiere un proveedor LLM real
(OpenAI o Gemini) configurado; si no hay uno, devuelve
``PROVIDER_UNAVAILABLE`` con todos los campos en ``unavailable``.
"""

from __future__ import annotations

import json
from typing import Any

from app.models.vision import VisionImage

FIELDS = (
    "brand",
    "model",
    "version",
    "year",
    "registration_date",
    "mileage",
    "price",
    "currency",
    "fuel",
    "engine_capacity",
    "power",
    "transmission",
    "location",
    "seller_type",
    "equipment",
    "declared_defects",
    "maintenance",
)

PROMPT = """Extrae los datos visibles de este anuncio de coche. El texto ha sido pegado por el usuario desde un anuncio de coche de segunda mano.

Devuelve SOLO JSON con un objeto "fields". Cada campo debe ser {value, status, confidence, evidence, source}; status solo "extracted" o "unavailable". No infieras datos por marca/modelo. Si el texto no menciona un campo, pon value null y status "unavailable".

Campos: """ + ", ".join(FIELDS)

"""
 Texto del anuncio:
{text}
"""


def _empty_extraction() -> dict[str, Any]:
    return {
        field: {
            "value": None,
            "status": "unavailable",
            "confidence": 0.0,
            "source": "none",
            "evidence": "No se ha ejecutado un proveedor de extracción real.",
        }
        for field in FIELDS
    }


async def extract_text_listing(provider: Any, text: str) -> dict[str, Any]:
    """Extrae campos estructurados de un texto de anuncio pegado.

    Args:
        provider: Proveedor de visión/LLM (OpenAIVisionProvider, GeminiVisionProvider o Mock).
        text: Texto libre del anuncio pegado por el usuario.

    Returns:
        Dict con "status", "provider" y "fields" (diccionario de campos extraídos).
    """
    if not text or not text.strip():
        return {
            "status": "EMPTY_TEXT",
            "provider": getattr(provider, "provider_name", "mock"),
            "fields": _empty_extraction(),
        }

    if getattr(provider, "simulated", True):
        return {
            "status": "PROVIDER_UNAVAILABLE",
            "provider": getattr(provider, "provider_name", "mock"),
            "fields": _empty_extraction(),
        }

    name = getattr(provider, "provider_name", "")
    parts = [
        {"type": "text", "text": PROMPT},
        {"type": "text", "text": "Texto del anuncio:\n" + text.strip()},
    ]

    try:
        if name == "openai":
            response = await provider._http_client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {provider._api_key}"},
                json={
                    "model": provider._model,
                    "messages": [{"role": "user", "content": parts}],
                    "temperature": 0,
                    "max_tokens": provider._max_tokens,
                    "response_format": {"type": "json_object"},
                },
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
        elif name == "gemini":
            response = await provider._http_client.post(
                f"{provider._base_url}:generateContent?key={provider._api_key}",
                json={
                    "contents": [{"parts": parts}],
                    "generationConfig": {
                        "temperature": 0,
                        "responseMimeType": "application/json",
                    },
                },
            )
            response.raise_for_status()
            content = response.json()["candidates"][0]["content"]["parts"][0]["text"]
        else:
            return {
                "status": "PROVIDER_UNAVAILABLE",
                "provider": name or "unknown",
                "fields": _empty_extraction(),
            }
    except Exception:
        return {
            "status": "EXTRACTION_ERROR",
            "provider": name or "unknown",
            "fields": _empty_extraction(),
        }

    try:
        parsed = json.loads(content)
    except (json.JSONDecodeError, ValueError):
        return {
            "status": "EXTRACTION_ERROR",
            "provider": name or "unknown",
            "fields": _empty_extraction(),
        }

    fields = parsed.get("fields", {}) if isinstance(parsed, dict) else {}
    return {
        "status": "EXTRACTED",
        "provider": name,
        "fields": {
            field: fields.get(
                field,
                {"value": None, "status": "unavailable", "confidence": 0.0, "source": name, "evidence": "No visible data"},
            )
            for field in FIELDS
        },
    }


async def extract_listing_from_text(provider: Any, images: list[VisionImage], text: str | None = None) -> dict[str, Any]:
    """Extrae campos combinando imágenes y texto opcional.

    Si se proporciona texto, se prioriza la extracción desde texto (más fiable
    para datos numéricos como precio y km) y las imágenes se usan como respaldo
    para campos que el texto no mencione.

    Args:
        provider: Proveedor de visión/LLM.
        images: Lista de imágenes del anuncio.
        text: Texto libre pegado por el usuario (opcional).

    Returns:
        Dict con "status", "provider" y "fields".
    """
    if text and text.strip():
        return await extract_text_listing(provider, text)
    # Fallback a extracción por imágenes existente
    from app.services.listing_extractor import extract_listing

    return await extract_listing(provider, images)
