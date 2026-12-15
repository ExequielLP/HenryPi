"""Chunking del corpus de Nubbix: lee los documentos y los corta en chunks."""

from dataclasses import dataclass
from pathlib import Path

import tiktoken

CORPUS = Path(__file__).resolve().parent.parent / "data" / "corpus"
TOKENIZADOR = tiktoken.get_encoding("cl100k_base")


@dataclass
class Chunk:
    chunk_id: str     # "it_manual.md_0": archivo + número de chunk dentro del archivo
    source: str       # "it_manual.md": documento de origen
    seccion: str      # "Solicitud de Accesos y Permisos"
    estrategia: str   # "seccion" o "fijo"
    content: str      # ruta de títulos + texto del pedazo (esto es lo que se embebe)


def leer_documentos(carpeta=CORPUS):
    """Lee los .md del corpus. El nombre del archivo hace de código del documento."""
    documentos = []
    for path in sorted(carpeta.glob("*.md")):
        texto = path.read_text(encoding="utf-8")
        titulo = next(l[2:].strip() for l in texto.splitlines() if l.startswith("# "))
        documentos.append({"source": path.name, "titulo": titulo, "texto": texto})
    return documentos


def chunk_por_seccion(doc):
    """Un chunk por cada `## `. El texto lleva la ruta 'Documento > Sección' adelante."""
    chunks, seccion, cuerpo = [], None, []

    def cerrar():
        texto = "\n".join(cuerpo).strip()
        if seccion and texto:
            chunks.append(Chunk(
                chunk_id=f"{doc['source']}_{len(chunks)}",
                source=doc["source"],
                seccion=seccion,
                estrategia="seccion",
                content=f"{doc['titulo']} > {seccion}\n{texto}",
            ))

    for linea in doc["texto"].splitlines():
        if linea.startswith("## "):
            cerrar()
            seccion, cuerpo = linea[3:].strip(), []
        elif seccion:
            cuerpo.append(linea)
    cerrar()
    return chunks

## aca comienza la estrategia de chunking fijo, que no depende de las secciones
def cuerpo_documento(doc):
    """El texto desde el primer `## `, sin el título del documento."""
    texto = doc["texto"]
    return texto[texto.index("## "):]


def seccion_en(texto, posicion):
    """El título `## ` más cercano antes de `posicion`."""
    inicio = texto.rfind("## ", 0, posicion + 3)
    return texto[inicio + 3: texto.index("\n", inicio)].strip()


def chunk_fijo(doc, tamanio=120, overlap=24):
    """Ventanas de `tamanio` tokens que se solapan `overlap` tokens."""
    texto = cuerpo_documento(doc)
    tokens = TOKENIZADOR.encode(texto)
    _, inicios = TOKENIZADOR.decode_with_offsets(tokens)   # carácter donde empieza cada token
    paso = tamanio - overlap
    chunks = []
    for i in range(0, len(tokens), paso):
        desde = inicios[i]
        hasta = inicios[i + tamanio] if i + tamanio < len(tokens) else len(texto)
        chunks.append(Chunk(
            chunk_id=f"{doc['source']}_{len(chunks)}",
            source=doc["source"],
            seccion=seccion_en(texto, desde),
            estrategia="fijo",
            content=texto[desde:hasta].strip(),
        ))
        if i + tamanio >= len(tokens):   # esta ventana ya llegó al final
            break
    return chunks


ESTRATEGIAS = {
    "seccion": chunk_por_seccion,
    "fijo": chunk_fijo,
}


def crear_chunks(estrategia):
    """Corta todos los documentos del corpus con la estrategia elegida."""
    cortar = ESTRATEGIAS[estrategia]
    return [chunk for doc in leer_documentos() for chunk in cortar(doc)]

def mostrar_chunks(chunks_por_seccion):
    for chunk in chunks_por_seccion:
        print(f"Chunk: {chunk.chunk_id}, Documento: {chunk.source}, Sección: {chunk.seccion}")

for doc in leer_documentos():
    mostrar_chunks(chunk_por_seccion(doc))