from sentence_transformers import SentenceTransformer
from pgvector.psycopg import register_vector
import psycopg
import tkinter as tk 
from tkinter import filedialog 
import os

connection = psycopg.connect(
    dbname = "AI_Document_Search",
    user = "postgres",
    password = os.environ["DB_PASSWORD"],
    host = "localhost",
    port = "5432"
)

register_vector(connection) 

print("Connection with PostgreSQL database has been establilshed successfully")
print("pgvector registered successfully")

model = SentenceTransformer("all-MiniLM-L6-v2")

def document_exists(connection, document_name): 
    cursor = connection.cursor()
    cursor.execute("""
    SELECT document_id FROM documents WHERE document_name = %s
    """, (document_name,))
    result = cursor.fetchone()
    cursor.close()
    return result 

def retrieve_chunks(query, model, document_id, k = 3): # Important to note that we are trying to retrieve the top 3 most relevant chunks.
    query_embedding = model.encode(query) 
    cursor = connection.cursor()    
    cursor.execute("""
    SELECT chunk_id, page_number, chunk_text, embedding <-> %s AS distance
    FROM chunks
    where document_id = %s
    ORDER BY distance
    LIMIT %s
    """, (query_embedding, document_id, k)) # THis is the only new part in the code and its operation is to calculate the distance between the query embedding and the embeddings stored in the database for the specified document_id. The <-> operator is used to compute the distance between two vectors (embeddings) in PostgreSQL. The results are ordered by distance, and only the top k results are returned.
    results = cursor.fetchall()
    cursor.close()
    return results

root = tk.Tk() 
root.withdraw()

pdf_path = filedialog.askopenfilename(title="Select a PDF file", filetypes=[("PDF files", "*.pdf")]) 

if not pdf_path:
    print("No file selected. Exiting the program.")
    connection.close()
    exit()

document_name = os.path.basename(pdf_path)

existing_document = document_exists(connection, document_name) 
if not existing_document: # Unlike the previous code, we are not inserting any new document into the database, instead we are trying to figure out the relevant chunks from the already existing documents.
    print(f"The Document {document_name} does not exist in the database.")
    print("Please upload the document first.") # If the uploaded document already exists in the database, then the following lines of code are executed.
    connection.close()
    exit()

document_id = existing_document[0] # Since Python recieves the document_id as a tuple like (x, ), we are just removing the comma and just retrieving the document_id out.
print(f"Using existing document '{document_name}' with ID {document_id} for chunk retrieval.")
query = input("Enter your query: ")
results = retrieve_chunks(query, model, document_id, k = 3)

print("Top 3 most relevant chunks:")
print("=" * 70)
print("Results : ")
print("=" * 70)

for result in results: # And since the results obtained is a tuple consisting of chunk_id, page_number, chunk_text and distance, we are just printing them one by one in a formatted manner.
    chunk_id = result[0]
    page_number = result[1]
    chunk_text = result[2]
    distance = result[3]
    print(f"Chunk ID: {chunk_id}, Page Number: {page_number}, Distance: {distance}")
    print("\n Chunk Text:\n")
    print(chunk_text)
    print("-" * 70)

connection.close()
print("Connection with PostgreSQL database has been closed successfully")