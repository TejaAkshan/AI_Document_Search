import os
import psycopg
from sentence_transformers import SentenceTransformer
from pgvector import Vector # Vector is a class provided by the pgvector library that represents a vector (or embedding) in PostgreSQL. It is used to store and manipulate vector data in the database, allowing for efficient similarity searches and other operations on high-dimensional data.
from pgvector.psycopg import register_vector

connection = psycopg.connect(
    dbname = "AI_Document_Search",
    user = "postgres",
    password = os.environ["DB_PASSWORD"],
    host = "Localhost",
    port = "5432"
)
register_vector(connection) # This command is used to register the pgvector extension with the PostgreSQL connection. The pgvector extension allows for the storage and manipulation of vector data (embeddings) in PostgreSQL. By registering the extension, you enable the use of vector data types and related functions in your database operations, allowing you to work with embeddings efficiently.

print("Connection with PostgreSQL database has been establilshed successfully")
print("pgvector registered successfully")

model = SentenceTransformer("all-MiniLM-L6-v2")

test_text = "This is a test texxt for generating embeddings and storing that embedding in the PostgreSQL database using pgvector"

embedding = model.encode(test_text)

print("Embedding generated successfully")
print("Embedding dimensions : ", len(embedding))

vector = Vector(embedding) # This line converts the vector created by python into something that PostgreSQL can undestand. 

cursor = connection.cursor()
cursor.execute("""
    SELECT chunk_id
    From chunks
    LIMIT 1
    """) # We are just fetching the first row from the 'chunks' table to just test the thing.
result = cursor.fetchone() # This command just does that (fetching the first row from the 'chunks' table).

if result is None:
    print("There are no rows that are found in the 'chunk' table.")
else:
    chunk_id =result[0]
    cursor.execute("""
    UPDATE chunks
    SET embedding = %s
    WHERE chunk_id = %s
    """, (vector, chunk_id)) # If there really is a row in the 'chunks' table, we are updating the embedding column of that row with the embedding that we generated just now using the sentence-transformers library.

    connection.commit() 

    print("Embedding has been successfully stored in the table")

cursor.close()
connection.close()