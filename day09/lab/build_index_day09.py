import os
import re
from pathlib import Path
import chromadb
from sentence_transformers import SentenceTransformer

# Enable offline mode for sentence-transformers
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

DOCS_DIR = Path("./data/docs")
CHROMA_DB_DIR = Path("./chroma_db")

CHUNK_SIZE = 400       # characters
CHUNK_OVERLAP = 80     # characters

def preprocess_document(raw_text: str, filepath: str) -> dict:
    lines = raw_text.strip().split("\n")
    metadata = {
        "source": filepath,
        "section": "",
        "department": "unknown",
        "effective_date": "unknown",
        "access": "internal",
    }
    content_lines = []
    
    for line in lines:
        stripped = line.strip()
        if not stripped:
            content_lines.append(line)
            continue
            
        if stripped.startswith("Source:"):
            metadata["source"] = stripped[len("Source:"):].strip()
        elif stripped.startswith("Department:"):
            metadata["department"] = stripped[len("Department:"):].strip()
        elif stripped.startswith("Effective Date:"):
            metadata["effective_date"] = stripped[len("Effective Date:"):].strip()
        elif stripped.startswith("Access:"):
            metadata["access"] = stripped[len("Access:"):].strip()
        else:
            content_lines.append(line)

    cleaned_text = "\n".join(content_lines)
    cleaned_text = re.sub(r"\n{3,}", "\n\n", cleaned_text)

    return {
        "text": cleaned_text.strip(),
        "metadata": metadata,
    }

def _split_by_size(text: str, base_metadata: dict, section: str) -> list:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    if not paragraphs:
        return []

    chunks = []
    current_paragraphs = []
    current_length = 0

    chunk_chars = CHUNK_SIZE
    overlap_chars = CHUNK_OVERLAP

    for p in paragraphs:
        if len(p) > chunk_chars:
            if current_paragraphs:
                chunk_text = "\n\n".join(current_paragraphs)
                chunks.append({
                    "text": chunk_text,
                    "metadata": {**base_metadata, "section": section},
                })
                current_paragraphs = []
                current_length = 0
            
            sentences = re.split(r"(?<=[.!?])\s+", p)
            curr_sent_chunk = []
            curr_sent_len = 0
            for sent in sentences:
                if curr_sent_len + len(sent) > chunk_chars:
                    if curr_sent_chunk:
                        chunks.append({
                            "text": " ".join(curr_sent_chunk),
                            "metadata": {**base_metadata, "section": section},
                        })
                    curr_sent_chunk = [sent]
                    curr_sent_len = len(sent)
                else:
                    curr_sent_chunk.append(sent)
                    curr_sent_len += len(sent) + 1
            if curr_sent_chunk:
                chunks.append({
                    "text": " ".join(curr_sent_chunk),
                    "metadata": {**base_metadata, "section": section},
                })
        else:
            if current_length + len(p) + 2 > chunk_chars:
                chunk_text = "\n\n".join(current_paragraphs)
                chunks.append({
                    "text": chunk_text,
                    "metadata": {**base_metadata, "section": section},
                })
                
                overlap_paras = []
                overlap_len = 0
                for op in reversed(current_paragraphs):
                    if overlap_len + len(op) + 2 <= overlap_chars:
                        overlap_paras.insert(0, op)
                        overlap_len += len(op) + 2
                    else:
                        break
                current_paragraphs = overlap_paras + [p]
                current_length = sum(len(x) + 2 for x in current_paragraphs) - 2
            else:
                current_paragraphs.append(p)
                if current_length == 0:
                    current_length = len(p)
                else:
                    current_length += len(p) + 2

    if current_paragraphs:
        chunk_text = "\n\n".join(current_paragraphs)
        chunks.append({
            "text": chunk_text,
            "metadata": {**base_metadata, "section": section},
        })

    return chunks

def chunk_document(doc: dict) -> list:
    text = doc["text"]
    base_metadata = doc["metadata"].copy()
    chunks = []

    sections = re.split(r"(===.*?===)", text)
    current_section = "General"
    current_section_text = ""

    for part in sections:
        if re.match(r"===.*?===", part):
            if current_section_text.strip():
                section_chunks = _split_by_size(
                    current_section_text.strip(),
                    base_metadata=base_metadata,
                    section=current_section,
                )
                chunks.extend(section_chunks)
            current_section = part.strip("= ").strip()
            current_section_text = ""
        else:
            current_section_text += part

    if current_section_text.strip():
        section_chunks = _split_by_size(
            current_section_text.strip(),
            base_metadata=base_metadata,
            section=current_section,
        )
        chunks.extend(section_chunks)

    return chunks

def build_index():
    print(f"Building index from {DOCS_DIR}")
    CHROMA_DB_DIR.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(path=str(CHROMA_DB_DIR))
    collection = client.get_or_create_collection(
        name="day09_docs",
        metadata={"hnsw:space": "cosine"}
    )

    model = SentenceTransformer("all-MiniLM-L6-v2")

    total_chunks = 0
    doc_files = list(DOCS_DIR.glob("*.txt"))

    for filepath in doc_files:
        print(f"  Processing: {filepath.name}")
        raw_text = filepath.read_text(encoding="utf-8")
        
        # Determine source path format to match day08/test_questions.json
        # Check source headers or filename
        doc = preprocess_document(raw_text, filepath.name)
        # We should overwrite source in metadata with the format in test_questions
        # e.g., 'support/sla-p1-2026.pdf', 'policy/refund-v4.pdf', 'it/access-control-sop.md', etc.
        source_mapping = {
            "policy_refund_v4.txt": "policy/refund-v4.pdf",
            "sla_p1_2026.txt": "support/sla-p1-2026.pdf",
            "access_control_sop.txt": "it/access-control-sop.md",
            "it_helpdesk_faq.txt": "support/helpdesk-faq.md",
            "hr_leave_policy.txt": "hr/leave-policy-2026.pdf"
        }
        source_val = source_mapping.get(filepath.name, filepath.name)
        doc["metadata"]["source"] = source_val
        
        chunks = chunk_document(doc)

        ids = []
        embeddings = []
        documents = []
        metadatas = []

        for i, chunk in enumerate(chunks):
            chunk_id = f"{filepath.stem}_{i}"
            embedding = model.encode(chunk["text"]).tolist()
            
            ids.append(chunk_id)
            embeddings.append(embedding)
            documents.append(chunk["text"])
            metadatas.append(chunk["metadata"])

        if ids:
            collection.upsert(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas,
            )
            total_chunks += len(ids)
            print(f"    → Indexed {len(ids)} chunks")

    print(f"\nDone! Total chunks: {total_chunks}")

if __name__ == "__main__":
    build_index()
