import os
import chromadb
from chromadb.utils import embedding_functions
from core.utils.logger import get_logger

logger = get_logger("VectorStore")


class VectorStore:
    def __init__(self, collection_name="hive_knowledge"):
        self.host = os.getenv("CHROMA_HOST", "chroma_db")
        self.port = os.getenv("CHROMA_PORT", "8000")

        try:
            self.client = chromadb.HttpClient(host=self.host, port=int(self.port))
            self.ef = embedding_functions.SentenceTransformerEmbeddingFunction(
                model_name="all-MiniLM-L6-v2"
            )
            self.collection = self.client.get_or_create_collection(
                name=collection_name,
                embedding_function=self.ef
            )
            logger.info(f"🧠 Vector Memory connected: {self.host}:{self.port}")
        except Exception as e:
            logger.error(f"❌ Vector Memory Connection Failed: {e}")
            self.collection = None

    def add_documents(self, documents, metadatas, ids):
        if self.collection:
            try:
                self.collection.add(documents=documents, metadatas=metadatas, ids=ids)
            except Exception as e:
                logger.error(f"❌ Add failed: {e}")

    def search(self, query, n_results=3):
        if not self.collection: return []
        try:
            results = self.collection.query(query_texts=[query], n_results=n_results)
            hits = []
            if results["documents"]:
                for i, doc in enumerate(results["documents"][0]):
                    hits.append({
                        "content": doc,
                        "metadata": results["metadatas"][0][i],
                        "distance": results["distances"][0][i] if results["distances"] else 0
                    })
            return hits
        except Exception as e:
            logger.error(f"❌ Search failed: {e}")
            return []