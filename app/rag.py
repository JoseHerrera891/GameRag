"""RF-05: generación de respuestas con los chunks recuperados como contexto (Groq)."""
import os
import re
from functools import lru_cache

from app.busqueda import buscar_chunks

GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

SISTEMA = (
    "Eres un asistente experto en videojuegos. Responde SOLO con la información del contexto. "
    "Cita las fuentes solo con su número entre corchetes simples, por ejemplo [1] o [2][3]; "
    "no uses otro formato de cita. "
    "Si el contexto no alcanza para responder, dilo claramente. "
    "Responde en el mismo idioma de la pregunta."
)


@lru_cache
def cliente_groq():
    from groq import Groq
    clave = os.getenv("GROQ_API_KEY")
    if not clave:
        raise RuntimeError("Falta GROQ_API_KEY en el archivo .env")
    return Groq(api_key=clave)


def armar_contexto(chunks):
    partes = []
    for i, c in enumerate(chunks, 1):
        partes.append(f"[{i}] {c['juego']['titulo']} ({c['tipo']}, {c['idioma']})\n{c['chunk_texto']}")
    return "\n\n".join(partes)


def generar(pregunta, chunks, temperatura=0.2):
    mensajes = [
        {"role": "system", "content": SISTEMA},
        {"role": "user", "content": f"Contexto:\n{armar_contexto(chunks)}\n\nPregunta: {pregunta}"},
    ]
    extra = {"reasoning_effort": "low"} if "gpt-oss" in GROQ_MODEL else {}
    r = cliente_groq().chat.completions.create(
        model=GROQ_MODEL, messages=mensajes, temperature=temperatura, max_tokens=1500, **extra)
    # gpt-oss a veces cita como 【2†L1-L4】; se deja como [2]
    return re.sub(r"【(\d+)[^】]*】", r"[\1]", r.choices[0].message.content)


def responder(db, pregunta, k=5, **filtros):
    """Recupera los k chunks más similares y genera la respuesta citando las fuentes."""
    chunks = buscar_chunks(db, pregunta, k=k, **filtros)
    if not chunks:
        return chunks, "No se encontraron fragmentos relevantes para la pregunta."
    return chunks, generar(pregunta, chunks)
