"""Chunking del corpus de Nubbix: lee los documentos y los corta en chunks."""

import hashlib
from dataclasses import dataclass
from pathlib import Path

import tiktoken

CORPUS = Path(__file__).resolve().parent.parent / "data" / "corpus"
TOKENIZADOR = tiktoken.get_encoding("cl100k_base")

# Metadata que NO está en los documentos: la definimos nosotros (el corpus no se modifica)
METADATA_DOCS = {
    "finance_processes.md": {"codigo": "FIN-PRO-01",  "version": "1.0", "vigente_desde": "2026-01-01"},
    "hr_policies.md":       {"codigo": "RRHH-POL-01", "version": "1.0", "vigente_desde": "2026-01-01"},
    "it_manual.md":         {"codigo": "IT-MAN-01",   "version": "1.0", "vigente_desde": "2026-01-01"},
}


def hash_documento(doc):
    """Huella del contenido: si el texto no cambia, el hash tampoco."""
    return hashlib.sha256(doc["texto"].encode("utf-8")).hexdigest()[:16]


@dataclass
class Chunk:
    chunk_id: str     # "it_manual.md_0": archivo + número de chunk dentro del archivo
    source: str       # "it_manual.md": documento de origen
    codigo: str       # "IT-MAN-01" (de METADATA_DOCS)
    titulo_doc: str   # "Manual de IT y Seguridad - Nubbix" (de la línea "# ")
    version: str      # "1.0" (de METADATA_DOCS)
    vigente_desde: str  # "2026-01-01" (de METADATA_DOCS)
    hash_doc: str     # huella del documento completo (calculada)
    seccion: str      # "Solicitud de Accesos y Permisos"
    estrategia: str   # "seccion" o "fijo-120-35"
    content: str      # ruta de títulos + texto del pedazo (esto es lo que se embebe)


def leer_documentos(carpeta=CORPUS):
    """Lee los .md del corpus y les suma la metadata de METADATA_DOCS (código, versión, vigencia)."""
    documentos = []
    for path in sorted(carpeta.glob("*.md")):
        texto = path.read_text(encoding="utf-8")
        titulo = next(l[2:].strip() for l in texto.splitlines() if l.startswith("# "))
        doc = {"source": path.name, "titulo": titulo, "texto": texto,
               **METADATA_DOCS[path.name]}
        doc["hash_doc"] = hash_documento(doc)
        documentos.append(doc)
    return documentos


def metadatos_doc(doc):
    """Los datos del documento que hereda cada uno de sus chunks."""
    return {"source": doc["source"], "codigo": doc["codigo"], "titulo_doc": doc["titulo"],
            "version": doc["version"], "vigente_desde": doc["vigente_desde"],
            "hash_doc": doc["hash_doc"]}


def chunk_por_seccion(doc):
    """Un chunk por cada `## `. El texto lleva la ruta 'Documento > Sección' adelante."""
    chunks, seccion, cuerpo = [], None, []

    def cerrar():
        texto = "\n".join(cuerpo).strip()
        if seccion and texto:
            chunks.append(Chunk(
                chunk_id=f"{doc['source']}_{len(chunks)}",
                seccion=seccion,
                estrategia="seccion",
                content=f"{doc['titulo']} > {seccion}\n{texto}",
                **metadatos_doc(doc),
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


def chunk_fijo(doc, tamanio=120, overlap=35):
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
            seccion=seccion_en(texto, desde),
            estrategia=f"fijo-{tamanio}-{overlap}",
            content=texto[desde:hasta].strip(),
            **metadatos_doc(doc),
        ))
        if i + tamanio >= len(tokens):   # esta ventana ya llegó al final
            break
    return chunks


def crear_chunks(estrategia):
    """Corta todo el corpus. estrategia: "seccion" o "fijo-<tamaño>-<overlap>", ej. "fijo-120-35"."""
    documentos = leer_documentos()
    if estrategia.startswith("fijo-"):
        _, tamanio, overlap = estrategia.split("-")
        return [c for doc in documentos for c in chunk_fijo(doc, int(tamanio), int(overlap))]
    if estrategia == "seccion":
        return [c for doc in documentos for c in chunk_por_seccion(doc)]
    raise ValueError(f"Estrategia desconocida: {estrategia}")

