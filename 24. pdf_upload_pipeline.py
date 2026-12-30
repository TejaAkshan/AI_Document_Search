import fitz
from sentence_transformers import SentenceTransformer
import faiss 
import numpy as np
import requests 
import psycopg
import tkinter as tk # This is a python library used to create a GUI for the user to select a PDF file from their system. It provides a file dialog that allows the user to browse and choose a file, making the process of selecting a PDF more user-friendly and interactive.
from tkinter import filedialog # This is a prt of the tkinter library that provides a dialog window for selecting files. It is used in this code to open a file selection dialog, allowing the user to choose a PDF file from their system. The filedialog.askopenfilename() function is called to display the dialog and return the path of the selected file.
import os 

model = SentenceTransformer("all-MiniLM-L6-v2")

connection = psycopg.connect(
    dbname = "AI_Document_Search",
    user = "postgres",
    password = os.environ["DB_PASSWORD"],
    host = "localhost",
    port = "5432"
)

def insert_document(connection, document_name): # This function is used to insert a new document into the "documents" table in the PostgreSQL database. It takes two parameters: connection, which is the connection object to the database, and document_name, which is the name of the document to be inserted. The function executes an SQL INSERT statement to add the document name to the "documents" table and returns the generated document_id for the newly inserted document.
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

def document_exists(connection, document_name): # This function checks if a document with the given name already exists in the "documents" table of the PostgreSQL database. It takes two parameters: connection, which is the connection object to the database, and document_name, which is the name of the document to be checked. The function executes an SQL SELECT statement to search for the document name in the "documents" table. If a matching record is found, it returns True; otherwise, it returns False.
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
        INSERT INTO chunks (document_id, page_number, chunk_text)
        VALUES (%s, %s, %s)
        """, (document_id, chunk["page"], chunk["text"]))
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

def create_vector_index(chunks):
    embeddings = []
    for chunk in chunks:
        embeddings.append(chunk["embedding"]) 
    embeddings = np.array(embeddings).astype("float32")
    dimension = embeddings.shape[1]    
    index = faiss.IndexFlatL2(dimension)
    index.add(embeddings) 
    return index

def retrieve_chunks(query, model, index, chunks, k = 3):
    query_embedding = model.encode(query) 
    query_embedding = np.array([query_embedding]).astype("float32") 
    distances, indices = index.search(query_embedding, k)
    results = [] 
    for i in indices[0]:
        results.append(chunks[i])
    return results, distances
    
def build_prompt(query, retrieved_chunks):
    context = ""
    for chunk in retrieved_chunks:
        context += chunk["text"] + "\n\n"
    prompt = f""" 
    You are a helpful AI Assistant. 
    Answer ONLY using the information provided below. 
    If the answer is not present in the context, say: 
    "I could not find the information in the document" 
    Context : {context} 
    Question : {query} 
    Answer: """
    return prompt

def ask_llm(prompt):
    url = "http://127.0.0.1:1234/v1/chat/completions"
    headers = {
        "Content-Type": "application/json"
    }
    data = {
        "model": "qwen/qwen3-8b",
        "messages": [
            {
                "role": "user", 
                "content": prompt
            }
        ],
        "temperature": 0.3
    }

    response = requests.post(url, headers=headers, json=data)

    response.raise_for_status()
    response_json = response.json()
    answer = response_json["choices"][0]["message"]["content"]
    return answer

root = tk.Tk() 
root.withdraw()

pdf_path = filedialog.askopenfilename(title="Select a PDF file", filetypes=[("PDF files", "*.pdf")]) 

document = extract_text(pdf_path)
chunks = create_chunks(document)   

import os 
document_name = os.path.basename(pdf_path)
existing_document = document_exists(connection, document_name)
if existing_document:
    print(f"Document '{document_name}' already exists in the database.")
    document_id = existing_document[0]
else:
    document_id = insert_document(connection, document_name)
    insert_chunks(connection, document_id, chunks)


chunks = generate_embeddings(chunks) 
index = create_vector_index(chunks)
query = input("What do you want to find: ")
results, distances = retrieve_chunks(query, model, index, chunks)
prompt = build_prompt(query, results)
print("\n\n\n")
for chunk in results:
    print("Page: ", chunk["page"])
    print(distances)
    print(chunk["text"])
    print("\n\n")
    print("-" * 50)
connection.close()
      