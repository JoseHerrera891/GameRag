"""Conexión compartida a MongoDB (la usan los scripts y la API)."""
import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / ".env")

# Modelos de embeddings: deben coincidir con las dimensiones de los índices vectoriales.
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")
EMBEDDING_DIM = 384
CLIP_MODEL = os.getenv("CLIP_MODEL", "clip-ViT-B-32")
CLIP_DIM = 512


@lru_cache
def get_client() -> MongoClient:
    uri = os.getenv("MONGO_URI")
    if not uri:
        raise RuntimeError("Configura MONGO_URI en el archivo .env (ver .env.example)")
    return MongoClient(uri, serverSelectionTimeoutMS=20000, appname="GameRAG")


def get_db():
    return get_client()[os.getenv("DB_NAME", "gamerag")]
