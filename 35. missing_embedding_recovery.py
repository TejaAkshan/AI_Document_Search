import os
import sys 
import numpy as np
import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer


connection = psycopg.connect(
    dbname="AI_Document_Search",
    user="postgres",
    password=os.environ["DB_PASSWORD"],
    host="localhost",
    port="5432"
)

register_vector(connection)

print("\nLoading embedding model...")
model = SentenceTransformer("all-MiniLM-L6-v2")
print("Embedding model loaded successfully!")

def get_missing_chunks(connection):
    print("\nChecking the database for missing embeddings...")
    with connection.cursor() as cursor:

        cursor.execute("""
            SELECT chunk_id, document_id, chunk_text
            FROM chunks
            WHERE embedding IS NULL
            ORDER BY document_id, chunk_id;
        """) # IS NULL is the how the SQL asks "is this thing empty". 

        missing_chunks = cursor.fetchall()
    print(f"Found {len(missing_chunks)} chunks with missing embeddings.")
    return missing_chunks

def recover_embeddings(connection, missing_chunks): # This funtion takes the list that get_missing_chunks returned.
    if not missing_chunks:
        print("\nNo missing embeddings found!") # If nothing is missing then print this
        return

    recovered_count = 0
    total_chunks = len(missing_chunks)
    print("\nStarting embedding recovery...\n")

    try:
        with connection.cursor() as cursor:
            for chunk_id, document_id, chunk_text in missing_chunks:
                if not chunk_text or not chunk_text.strip():
                    raise ValueError(
                        f"Chunk {chunk_id} contains empty text."
                    )
                embedding = model.encode(
                    chunk_text,
                    convert_to_numpy=True
                ) # Generate the embedding from the existing chunk text
                embedding = np.asarray(
                    embedding,
                    dtype=np.float32
                ) # Convert the embedding to a NumPy array with float32 data type
                if embedding.shape != (384,): # Verifying the embedding dimensions for the all-MiniLM-L6-v2 model
                    raise ValueError(
                        f"Invalid embedding dimensions for chunk {chunk_id}: "
                        f"{embedding.shape}"
                    )

                # Update the existing database record
                cursor.execute("""
                    UPDATE chunks
                    SET embedding = %s
                    WHERE chunk_id = %s
                    AND embedding IS NULL;
                """, (embedding, chunk_id))

                if cursor.rowcount == 1:
                    recovered_count += 1

                print(
                    f"Recovered {recovered_count}/{total_chunks} | "
                    f"Document ID: {document_id} | "
                    f"Chunk ID: {chunk_id}"
                )

        connection.commit()
        print("\nEmbedding recovery completed!")
        print(f"Total embeddings recovered: {recovered_count}")
    except Exception:
        connection.rollback()
        print("\nRecovery failed. Database changes were rolled back.")
        raise

def verify_embeddings(connection):
    print("\n" + "=" * 65)
    print("EMBEDDING RECOVERY VERIFICATION")
    print("=" * 65)
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT
                document_id,
                COUNT(*) AS total_chunks,
                COUNT(embedding) AS chunks_with_embeddings,
                COUNT(*) FILTER (
                    WHERE embedding IS NULL
                ) AS missing_embeddings
            FROM chunks
            GROUP BY document_id
            ORDER BY document_id;
        """) # This verifies and fetches the number of embeddings that are found and missing embeddings that are found.

        results = cursor.fetchall()

    print(
        f"{'Document ID':<15}"
        f"{'Total Chunks':<16}"
        f"{'With Embeddings':<20}"
        f"{'Missing':<12}"
    ) # :<n means "left align and pad to 15 characters wide to the edge." This is done so that every column lines up.
    print("-" * 65)
    total_chunks = 0
    total_with_embeddings = 0
    total_missing = 0
    for document_id, total, with_embeddings, missing in results:
        print(
            f"{document_id:<15}"
            f"{total:<16}"
            f"{with_embeddings:<20}"
            f"{missing:<12}"
        )
        total_chunks += total
        total_with_embeddings += with_embeddings
        total_missing += missing
    print("-" * 65)
    print(f"Total chunks: {total_chunks}")
    print(f"Chunks with embeddings: {total_with_embeddings}")
    print(f"Chunks missing embeddings: {total_missing}")
    if total_missing == 0:
        print("\nSUCCESS: All chunks have embeddings!")
    else:
        print("\nWARNING: Some embeddings are still missing.")

def main():
    try:
        print("\nConnecting to AI_Document_Search...")
        missing_chunks = get_missing_chunks(connection)
        recover_embeddings(connection, missing_chunks)
        verify_embeddings(connection)
    except Exception as error:
        print(f"\nPROGRAM FAILED: {error}")
        sys.exit(1)
    finally:
        connection.close()
        print("\nDatabase connection closed.")

if __name__ == "__main__":
    main()
