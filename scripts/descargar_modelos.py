from sentence_transformers import SentenceTransformer

print("Descargando modelo de texto multilingue...")
texto = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
v = texto.encode("prueba de embedding")
print("Texto OK, dimensiones:", len(v))

print("Descargando CLIP...")
clip = SentenceTransformer("clip-ViT-B-32")
v = clip.encode("a screenshot of a video game")
print("CLIP OK, dimensiones:", len(v))
