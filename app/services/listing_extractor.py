"""Structured listing extraction using configured real vision providers.

This is deliberately separate from inspection VisionService: inspection keeps
its defect schema, while this adapter returns provenance per advertisement field.
"""
from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any

from app.models.vision import VisionImage

FIELDS = ("brand", "model", "version", "year", "registration_date", "mileage", "price", "currency", "fuel", "engine_capacity", "power", "transmission", "location", "seller_type", "equipment", "declared_defects", "maintenance")
PROMPT = """Extrae datos visibles de este anuncio de coche. Devuelve SOLO JSON con un objeto 'fields'. Cada campo debe ser {value,status,confidence,evidence,source}; status solo extracted o unavailable. No infieras datos por marca/modelo. Si hay contradicciones entre imágenes, value debe ser null y añade el conflicto en evidence. Campos: """ + ", ".join(FIELDS)


def _images(images: list[VisionImage]) -> list[dict[str, Any]]:
    result = []
    for image in images:
        raw = Path(image.file_path).read_bytes()
        mime = "image/png" if str(image.file_path).lower().endswith(".png") else "image/jpeg"
        result.append({"type": "image_url", "image_url": {"url": f"data:{mime};base64,{base64.b64encode(raw).decode()}"}})
    return result


async def extract_listing(provider: Any, images: list[VisionImage]) -> dict[str, Any]:
    if not images or getattr(provider, "simulated", True):
        return {"status": "PROVIDER_UNAVAILABLE", "provider": getattr(provider, "provider_name", "mock"), "fields": {field: {"value": None, "status": "unavailable", "confidence": 0.0, "source": "none", "evidence": "No hay proveedor real configurado."} for field in FIELDS}}
    parts = [{"type": "text", "text": PROMPT}, *_images(images)]
    name = getattr(provider, "provider_name", "")
    if name == "openai":
        response = await provider._http_client.post("https://api.openai.com/v1/chat/completions", headers={"Authorization": f"Bearer {provider._api_key}"}, json={"model": provider._model, "messages": [{"role": "user", "content": parts}], "temperature": 0, "max_tokens": provider._max_tokens, "response_format": {"type": "json_object"}})
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
    elif name == "gemini":
        gemini_parts = [{"text": PROMPT}]
        for item in _images(images):
            data = item["image_url"]["url"].split(",", 1)[1]
            gemini_parts.append({"inline_data": {"mime_type": "image/jpeg", "data": data}})
        response = await provider._http_client.post(f"{provider._base_url}:generateContent?key={provider._api_key}", json={"contents": [{"parts": gemini_parts}], "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}})
        response.raise_for_status()
        content = response.json()["candidates"][0]["content"]["parts"][0]["text"]
    else:
        return {"status": "PROVIDER_UNAVAILABLE", "provider": name or "unknown", "fields": {}}
    parsed = json.loads(content)
    fields = parsed.get("fields", {})
    return {"status": "EXTRACTED", "provider": name, "fields": {field: fields.get(field, {"value": None, "status": "unavailable", "confidence": 0.0, "source": name, "evidence": "No visible data"}) for field in FIELDS}}
