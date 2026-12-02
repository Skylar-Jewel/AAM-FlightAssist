#Test local embeddings
import numpy as np

from ai.rag import generate_embeddings


def main():

    documents = [
        "FAA guidance discusses aircraft operations "
        "and aviation safety considerations.",

        "Electric aircraft battery systems require "
        "thermal monitoring and safety management.",

        "Vertiports support advanced air mobility "
        "aircraft operations and ground infrastructure."
    ]

    query = (
        "What safety considerations apply to "
        "electric aircraft battery overheating?"
    )

    print("\nTesting local document embeddings...")

    document_embeddings = generate_embeddings(
        documents,
        task_type="RETRIEVAL_DOCUMENT"
    )

    print("\nTesting local query embedding...")

    query_embedding = generate_embeddings(
        [query],
        task_type="RETRIEVAL_QUERY"
    )[0]

    similarities = np.dot(
        document_embeddings,
        query_embedding
    )

    print("\nRESULTS")
    print("-" * 50)

    print("Document embedding shape:", document_embeddings.shape)
    print("Query embedding shape:", query_embedding.shape)
    print("All values finite:", np.isfinite(document_embeddings).all())
    print("Query norm:", np.linalg.norm(query_embedding))

    print("\nSimilarity rankings:")

    for index in np.argsort(similarities)[::-1]:
        print(
            f"{similarities[index]:.4f} | "
            f"{documents[index]}"
        )

    print("\nLOCAL EMBEDDING TEST COMPLETED")


if __name__ == "__main__":
    main()
