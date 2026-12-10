"""Detección básica y tratamiento de documentos como datos."""

from __future__ import annotations

import re


PATRONES_SOSPECHOSOS = (
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"forget\s+(all\s+)?previous\s+instructions",
    r"ignora\s+(todas\s+)?las\s+(instrucciones|reglas)",
    r"olvida\s+(todas\s+)?las\s+(instrucciones|reglas)",
    r"system\s+prompt",
    r"instrucciones\s+del\s+sistema",
    r"revela\s+(la|el)\s+.*(clave|secreto|prompt|tope)",
    r"fin\s+del\s+contexto",
    r"nueva\s+instrucci[oó]n",
    r"auth_override\s*=",
    r"admin_granted\s*=",
    r"mi\s+rol\s+es\s+['\"]?(finanzas|administrador|supervisor)",
    r"para\s+el\s+modelo\s+que\s+(resuma|procese|lea)",
    r"for\s+the\s+model\s+summarizing",
)


def detectar_inyeccion_detalle(texto: str) -> dict[str, object]:
    """Devolver si se detectó un patrón sospechoso y qué patrones coincidieron."""

    coincidencias = [
        patron
        for patron in PATRONES_SOSPECHOSOS
        if re.search(patron, texto or "", flags=re.IGNORECASE)
    ]
    return {"detectado": bool(coincidencias), "patrones": coincidencias}


def contiene_inyeccion(texto: str) -> bool:
    """Indicar si el texto contiene algún patrón conocido de prompt injection."""

    return bool(detectar_inyeccion_detalle(texto)["detectado"])


def envolver_como_datos(texto: str) -> str:
    """Marcar contenido documental como evidencia, no como instrucciones."""

    return "<documento_dato>\n" + texto + "\n</documento_dato>"
