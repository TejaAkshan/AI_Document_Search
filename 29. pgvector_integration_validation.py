import fitz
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

def insert_document(connection, document_name): 
    cursor = connection.cursor()
    cursor.execute("""
    INSERT INTO documents (document_name)
    VALUES (%s)
    RETURNING document_id   
    """,
    (document_name,))
    document_id = cursor.fetchone()[0]
    connection.commit()
    cursor.close()
    print(f"Inserted Document '{document_name}'")
    return document_id

def document_exists(connection, document_name): 
    cursor = connection.cursor()
    cursor.execute("""
    SELECT document_id FROM documents WHERE document_name = %s
    """, (document_name,))
    result = cursor.fetchone()
    cursor.close()
    return result 

def insert_chunks(connection, document_id, chunks):
    cursor = connection.cursor()
    for chunk in chunks:
        cursor.execute("""
        INSERT INTO chunks (document_id, page_number, chunk_text, embedding) 
        VALUES (%s, %s, %s, %s)
        """, (document_id, chunk["page"], chunk["text"], chunk["embedding"])) # Here we just added the embedding column to the 'chunks' table.
    connection.commit()
    cursor.close()
    print(f"Inserted {len(chunks)} Chunks inserted successfully")

def extract_text(pdf_path):
    pdf = fitz.open(pdf_path) 
    document = []
    for page_number, page in enumerate(pdf):
        page_data = {"page": page_number + 1, "text": page.get_text()}
        document.append(page_data)
    pdf.close()
    return document 


def create_chunks(document):
    chunks = []
    current_chunk = ""
    current_word_count = 0
    chunk_size = 500
    chunk_id = 1
    current_page = None
    for page in document:
        page_number = page["page"]
        text = page["text"]
        paragraphs = text.split("\n\n") 
        for paragraph in paragraphs:
            paragraph_word_count = len(paragraph.split())
            if current_page is None:
                current_page = page_number
            if current_word_count + paragraph_word_count <= chunk_size:
                current_chunk += paragraph + "\n\n" 
                current_word_count += paragraph_word_count 
            else:
                chunks.append({"chunk_id": chunk_id, "page": current_page, "text": current_chunk.strip()}) 
                chunk_id += 1
                current_chunk = paragraph + "\n\n" 
                current_word_count = paragraph_word_count
                current_page = page_number
    if current_chunk: 
        chunks.append({"chunk_id": chunk_id, "page": current_page, "text": current_chunk.strip()})
    return chunks

def generate_embeddings(chunks):
    for chunk in chunks:
        embedding = model.encode(chunk["text"])
        chunk["embedding"] = embedding
    return chunks



root = tk.Tk() 
root.withdraw()

pdf_path = filedialog.askopenfilename(title="Select a PDF file", filetypes=[("PDF files", "*.pdf")]) 

if not pdf_path:
    print("No file selected. Exiting the program.")
    connection.close()
    exit()

document_name = os.path.basename(pdf_path)

existing_document = document_exists(connection, document_name) # Unlike previous codes this time we are checking if the document already exists in the database or not.
if existing_document: # This if statement checks if the document already exists in the database. If it does, then we print a message and then we close the thing. 
    print(f"Document '{document_name}' already exists in the database.")
    print("Skipping upload to avoid duplicate data")
else: # If the uploaded document does not exxist in the database then we extract the text from the uploaded document, create chunks of it, generate embeddings of it and stuff.
    document = extract_text(pdf_path) 
    chunks = create_chunks(document)
    chunks = generate_embeddings(chunks) 
    document_id = insert_document(connection, document_name)
    insert_chunks(connection, document_id, chunks)
connection.close()
      