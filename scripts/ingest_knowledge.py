import os
import sys
import uuid

# Proje kök dizinini path'e ekle
sys.path.append(os.getcwd())

from core.memory.vector_store import VectorStore


def ingest_project_code():
    print("🚀 Starting Knowledge Ingestion...")
    store = VectorStore()

    base_dir = "/app"  # Docker içindeki çalışma dizini
    target_extensions = [".py", ".md", ".txt"]
    ignore_dirs = ["__pycache__", ".git", ".venv", "runs", "chroma_data", "tests"]

    docs = []
    metas = []
    ids = []

    print(f"📂 Scanning directory: {base_dir}")

    for root, dirs, files in os.walk(base_dir):
        # Gereksiz klasörleri atla
        dirs[:] = [d for d in dirs if d not in ignore_dirs]

        for file in files:
            if any(file.endswith(ext) for ext in target_extensions):
                filepath = os.path.join(root, file)

                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        content = f.read()

                    if len(content) < 50: continue  # Çok kısa dosyaları geç

                    # Dosya yolunu temizle (Metadata için)
                    rel_path = os.path.relpath(filepath, base_dir)

                    # Chunking (Basitçe dosyayı alıyoruz, ileride bölebiliriz)
                    # Token limitini aşmamak için 2000 karakterle sınırlıyoruz (MVP)
                    docs.append(content[:2000])
                    metas.append({"source": rel_path, "type": "code"})
                    ids.append(str(uuid.uuid4()))

                    print(f"  Running ingestion for: {rel_path}")

                except Exception as e:
                    print(f"  Skipping {file}: {e}")

    if docs:
        store.add_documents(docs, metas, ids)
        print(f"\n✅ SUCCESS: Ingested {len(docs)} documents into Long-Term Memory.")
    else:
        print("⚠️ No documents found to ingest.")


if __name__ == "__main__":
    ingest_project_code()