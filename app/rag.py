"""RF-05: generación de respuestas con los chunks recuperados como contexto (Groq)."""
import os
from functools import lru_cache

from app.busqueda import buscar_chunks

GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

SISTEMA = (
    "Eres un asistente experto en videojuegos. Responde SOLO con la información del contexto. "
    "Cita las fuentes con su número entre corchetes, por ejemplo [1]. "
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
    r = cliente_groq().chat.completions.create(
        model=GROQ_MODEL, messages=mensajes, temperature=temperatura, max_tokens=700)
    return r.choices[0].message.content


def responder(db, pregunta, k=5, **filtros):
    """Recupera los k chunks más similares y genera la respuesta citando las fuentes."""
    chunks = buscar_chunks(db, pregunta, k=k, **filtros)
    if not chunks:
        return chunks, "No se encontraron fragmentos relevantes para la pregunta."
    return chunks, generar(pregunta, chunks)
