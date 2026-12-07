"""
Estrategias de chunking de GameRAG.

Las tres usan el tokenizador del propio modelo de embeddings para medir tokens,
así ningún chunk supera la ventana que el modelo realmente lee.

* fixed-size     : ventanas de CHUNK_TOKENS tokens con OVERLAP_TOKENS de traslape.
* sentence-aware : grupos de hasta MAX_ORACIONES oraciones con OVERLAP_ORACIONES de
                   traslape, cortando antes si el grupo pasa de CHUNK_TOKENS tokens.
* semantic       : oraciones consecutivas se agrupan mientras la similitud coseno entre
                   oraciones vecinas (con ventana de contexto ±1) sea >= UMBRAL_SEMANTICO.
"""
import re

import numpy as np

CHUNK_TOKENS = 256
OVERLAP_TOKENS = 32
MAX_ORACIONES = 5
OVERLAP_ORACIONES = 1
UMBRAL_SEMANTICO = 0.75
MIN_ORACIONES_SEMANTICO = 2

PARAMETROS = {
    "fixed-size": {"chunk_tokens": CHUNK_TOKENS, "overlap_tokens": OVERLAP_TOKENS},
    "sentence-aware": {"max_oraciones": MAX_ORACIONES, "overlap_oraciones": OVERLAP_ORACIONES,
                       "max_tokens": CHUNK_TOKENS},
    "semantic": {"umbral_coseno": UMBRAL_SEMANTICO, "ventana": 1,
                 "min_oraciones": MIN_ORACIONES_SEMANTICO, "max_tokens": CHUNK_TOKENS},
}
IDIOMA_NLTK = {"es": "spanish", "en": "english"}


def _nltk_listo():
    import nltk
    try:
        nltk.data.find("tokenizers/punkt_tab")
    except LookupError:
        nltk.download("punkt_tab", quiet=True)
    return nltk


def oraciones(texto: str, idioma: str):
    nltk = _nltk_listo()
    salida = []
    for parrafo in re.split(r"\n+", texto):
        parrafo = parrafo.strip()
        if parrafo:
            salida += [o.strip() for o in nltk.sent_tokenize(parrafo, IDIOMA_NLTK[idioma]) if o.strip()]
    return salida


def contar_tokens(tokenizer, texto: str) -> int:
    return len(tokenizer(texto, add_special_tokens=False)["input_ids"])


def fixed_size(texto: str, tokenizer):
    enc = tokenizer(texto, add_special_tokens=False, return_offsets_mapping=True)
    offsets = enc["offset_mapping"]
    paso = CHUNK_TOKENS - OVERLAP_TOKENS
    chunks = []
    for inicio in range(0, len(offsets), paso):
        fin = min(inicio + CHUNK_TOKENS, len(offsets))
        chunks.append(texto[offsets[inicio][0]:offsets[fin - 1][1]].strip())
        if fin == len(offsets):
            break
    return [c for c in chunks if c]


def _agrupar(oraciones_, cortes_forzados, tokenizer):
    """Une oraciones en chunks respetando cortes y el máximo de tokens."""
    chunks, actual, tokens = [], [], 0
    for i, o in enumerate(oraciones_):
        t = contar_tokens(tokenizer, o)
        if actual and (i in cortes_forzados or tokens + t > CHUNK_TOKENS):
            chunks.append(" ".join(actual))
            actual, tokens = [], 0
        actual.append(o)
        tokens += t
    if actual:
        chunks.append(" ".join(actual))
    return chunks


def sentence_aware(texto: str, idioma: str, tokenizer):
    ors = oraciones(texto, idioma)
    paso = MAX_ORACIONES - OVERLAP_ORACIONES
    chunks = []
    for inicio in range(0, len(ors), paso):
        grupo = ors[inicio:inicio + MAX_ORACIONES]
        # si el grupo excede la ventana del modelo, se parte sin perder oraciones
        chunks += _agrupar(grupo, set(), tokenizer)
        if inicio + MAX_ORACIONES >= len(ors):
            break
    return chunks


def similitudes_vecinas(ors, modelo):
    """Similitud coseno entre la oración i y la i+1, cada una con contexto ±1 oración."""
    if len(ors) < 2:
        return np.array([])
    ventanas = [" ".join(ors[max(0, i - 1):i + 2]) for i in range(len(ors))]
    emb = modelo.encode(ventanas, normalize_embeddings=True, batch_size=64)
    return np.sum(emb[:-1] * emb[1:], axis=1)


def semantic(texto: str, idioma: str, modelo, umbral: float = UMBRAL_SEMANTICO):
    ors = oraciones(texto, idioma)
    sims = similitudes_vecinas(ors, modelo)
    cortes, ultimo = set(), 0
    for i, s in enumerate(sims, start=1):  # corte antes de la oración i
        if s < umbral and i - ultimo >= MIN_ORACIONES_SEMANTICO:
            cortes.add(i)
            ultimo = i
    return _agrupar(ors, cortes, modelo.tokenizer)


def dividir(texto: str, estrategia: str, idioma: str, modelo):
    if estrategia == "fixed-size":
        return fixed_size(texto, modelo.tokenizer)
    if estrategia == "sentence-aware":
        return sentence_aware(texto, idioma, modelo.tokenizer)
    if estrategia == "semantic":
        return semantic(texto, idioma, modelo)
    raise ValueError(estrategia)
