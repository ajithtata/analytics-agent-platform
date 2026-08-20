from sentence_transformers import SentenceTransformer
from schemas.synonyms import SYNONYMS
from sentence_transformers import CrossEncoder
import chromadb
import hashlib
import re
import json
from datetime import datetime

class MemoryAgent:

    def __init__(self):

        self.model = SentenceTransformer(
            "BAAI/bge-base-en-v1.5"
        )

        self.reranker = CrossEncoder(
            "cross-encoder/ms-marco-MiniLM-L-6-v2"
        )
        self.embedding_dimension = len(
            self.get_embedding("test")
        )

        self.chroma_client = chromadb.PersistentClient(
            path="memory/chroma_db"
        )

        self.collection = self.chroma_client.get_or_create_collection(
            name="conversation_memory"
        )

    def preprocess(self, text: str):

        text = text.lower()

        text = re.sub(
            r"[^\w\s]",
            "",
            text
        )

        return text.strip()


    def get_embedding(self, text: str):

        embedding = self.model.encode(
            text,
            normalize_embeddings=True
        )

        return embedding.tolist()
    
    def generate_id(
        self,
        user_id: str,
        question: str,
        timestamp: str
    ):

        key = f"{user_id}|{question}|{timestamp}"

        return hashlib.sha256(
            key.encode()
        ).hexdigest()
    
    def save_interaction(self, user_id, interaction):
        print("saving the interaction in Chroma DB...")
        interaction["original_question"] = interaction["question"]

        interaction["search_text"] = self.expand_query(
            self.preprocess(interaction["question"])
        )

        embedding = self.get_embedding(
            interaction["search_text"]
        )
        document = json.dumps(
                interaction,
                ensure_ascii=False
        )
        print(f"document for saving ...:{document}")
        interaction["created_at"] = (
            datetime.now().isoformat()
        )

        memory_id = self.generate_id(
            user_id,
            interaction["question"],
            interaction["created_at"]
        )
        
        self.collection.upsert(
            ids = [memory_id],
            embeddings=[embedding],
            documents=[document],
            metadatas=[{
                "user_id": user_id,
                "category": interaction["category"],
                "created_at": interaction["created_at"],
                "has_dax": bool(interaction.get("dax")),
            }]
        )
    print("Memory stored in ChromaDB")

    def semantic_search(
        self,
        user_id,
        question
    ):
        query = self.expand_query(
            self.preprocess(question)
        )

        embedding = self.get_embedding(query)

        results = self.collection.query(

            query_embeddings=[embedding],

            n_results=10,

            where={"user_id": user_id}
        )

        if len(results["ids"][0]) == 0:
            return None
        
        documents = results["documents"][0]

        metadata = results["metadatas"][0]

        distances = results["distances"][0]

        pairs = []
        for document in documents:
            pairs.append(
                (
                    question,
                    document
                )
            )

        scores = self.reranker.predict(
            pairs
        )

        distances = results["distances"][0]

        metadata = results["metadatas"][0]

        ranked = []

        for score, document, meta, distance in zip(scores,documents,metadata,distances):
            ranked.append({
                "score": float(score),
                "distance": float(distance),
                "document": document,
                "metadata": meta
            })

        ranked.sort(
            key=lambda x: x["score"],
            reverse=True
        )

        best = ranked[0]
        print(f"Best ranked result is : {best}")

        interaction = json.loads(best["document"])

        return {
            "match": interaction,
            "metadata": best["metadata"],
            "score": best["score"]
        }

    def expand_query(self,text):

        text = text.lower()

        expanded = [text]

        for word, synonyms in SYNONYMS.items():

            if word in text:

                expanded.extend(synonyms)

        return " ".join(expanded)