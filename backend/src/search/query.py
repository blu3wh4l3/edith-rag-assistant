import chromadb
from sentence_transformers import SentenceTransformer, CrossEncoder
from config import EMBEDDING_MODEL, CHROMA_DB_PATH, COLLECTION_NAME


def semantic_search(
    query, vuln_type=None, top_k=5, content_type=None, min_cross_encoder_score=0.2
):
    model = SentenceTransformer(EMBEDDING_MODEL)
    cross_encoder_model = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")

    client = chromadb.PersistentClient(path=str(CHROMA_DB_PATH))
    collection = client.get_or_create_collection(COLLECTION_NAME)

    print(f"Vulnerability type: {vuln_type}")

    conditions = []
    if vuln_type:
        conditions.append({"vuln_type": vuln_type})
    if content_type:
        conditions.append({"content_type": content_type})

    if not conditions:
        where_filter = None
    elif len(conditions) == 1:
        where_filter = conditions[0]
    else:
        where_filter = {"$and": conditions}

    query_embedding = model.encode([query]).tolist()
    results = collection.query(
        query_embeddings=query_embedding, n_results=top_k, where=where_filter
    )

    sentence_pairs = []
    output = []
    result_texts = []
    if not results["documents"][0]:
        return output

    for doc, meta, dist in zip(
        results["documents"][0], results["metadatas"][0], results["distances"][0]
    ):
        output.append(
            {
                "title": meta.get("title", ""),
                "source": meta.get("source", ""),
                "section": meta.get("section", ""),
                "url": meta.get("url", ""),
                "text": doc,
                "bi_encoder_score": dist,
            }
        )

        result_texts.append(doc)
        sentence_pairs.append([query, doc])
    reranking_scores = cross_encoder_model.predict(sentence_pairs)
    reranked_results = list(zip(result_texts, reranking_scores))

    indexed_scores = list(enumerate(reranked_results))

    if not reranked_results:
        print("No results found.")

    else:
        sorted_reranked_results = sorted(
            indexed_scores, key=lambda pair: pair[1][1], reverse=True
        )

        final_results = [
            {**output[original_index], "cross_encoder_score": score}
            for original_index, (_, score) in sorted_reranked_results
        ]
    # Check if the re-ranking result does not nearly matches with the query
    if final_results[0]["cross_encoder_score"] < min_cross_encoder_score:
        return []
    return final_results
