import fitz
import os
import psycopg
from sentence_transformers import SentenceTransformer
import tkinter as tk
from tkinter import filedialog, messagebox # This is for the GUI components
from pgvector.psycopg import register_vector

connection = psycopg.connect(
    dbname = "AI_Document_Search",
    user = "postgres",
    password = os.environ["DB_PASSWORD"],
    host = "localhost",
    port = "5432"
)

model = SentenceTransformer("all-MiniLM-L6-v2")

register_vector(connection)

print("Connection with PostgreSQL database has been established successfully")
print("pgvector registered successfully")

current_document = {
    "id": None,
    "name": None,
} # This will hold the current document's ID and name after upload so that we can use it for searching later.

def document_exists(connection, document_name):
    cursor = connection.cursor()
    cursor.execute("""
    SELECT document_id FROM documents WHERE document_name = %s
    """, (document_name,))
    result = cursor.fetchone()
    cursor.close()
    return result

def insert_document(connection, document_name):
    cursor = connection.cursor()
    cursor.execute("""
    INSERT INTO documents (document_name) VALUES (%s) RETURNING document_id
    """, (document_name,))
    document_id = cursor.fetchone()[0]
    connection.commit()
    cursor.close()
    return document_id

def insert_chunk(document_id, chunks):
    cursor = connection.cursor()
    for chunk in chunks:
        cursor.execute("""
        INSERT INTO chunks (document_id, page_number, chunk_text, embedding)
        VALUES (%s, %s, %s, %s)
        """, (document_id, chunk['page_number'], chunk['chunk_text'], chunk['embedding']))
        connection.commit()
    cursor.close()

def extract_text(pdf_path):
    pdf = fitz.open(pdf_path)
    document = []
    for page_number, page in enumerate(pdf):
        document.append({
            "page" : page_number + 1,
            "text" : page.get_text()
        })
    pdf.close()
    return document

def create_chunks(document):
    chunks = []
    current_chunk = ""
    current_word_count = 0
    chunk_sze = 500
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
            if current_word_count + paragraph_word_count <= chunk_sze:
                current_chunk += paragraph + "\n\n"
                current_word_count += paragraph_word_count
            else:
                chunks.append({
                    "chunk_id" : chunk_id,
                    "page_number" : current_page,
                    "chunk_text" : current_chunk.strip()
                })
                chunk_id += 1
                current_chunk = paragraph + "\n\n"
                current_word_count = paragraph_word_count
                current_page = page_number
    if current_chunk:
        chunks.append({
            "chunk_id" : chunk_id,
            "page_number" : current_page,
            "chunk_text" : current_chunk.strip()
        })
        return chunks

def generate_embeddings(chunks, model):
    for chunk in chunks:
        chunk["embedding"] = model.encode(chunk["chunk_text"])
    return chunks
    
def upload_pdf():
    pdf_path = filedialog.askopenfilename(title="Select a PDF file", filetypes=[("PDF files", "*.pdf")])
    if not pdf_path:
        return
    document_name = os.path.basename(pdf_path)
    existing_document = document_exists(connection, document_name)
    if existing_document:
        document_id = existing_document[0]
        current_document["id"] = document_id
        current_document["name"] = document_name
        selected_document_label.config(text=f"Document: {document_name}")
        status_label.config(text=f"Document '{document_name}' already exists in the database.")
        return
    status_label.config(text=f"Extracting text...")
    root.update_idletasks() # This line is used to update the GUI immediately after changing the status_label text. It ensures that the user sees the updated status before the potentially time-consuming text extraction process begins.

    document = extract_text(pdf_path)
    status_label.config(text = f"Extracted {len(document)} pages from the PDF. Creating Chunks...") # status_label.config is used to update the text of the status_label widget in the GUI. It provides feedback to the user about the current status of the document processing.
    root.update_idletasks()
    chunks = create_chunks(document)
    status_label.config(text = f"Created {len(chunks)} chunks. Generating Embeddings...")
    root.update_idletasks()
    chunks = generate_embeddings(chunks)
    status_label.config(text = f"Storing the document in PostgreSQL...")
    root.update_idletasks()
    document_id = insert_document(document_name)
    insert_chunk(document_id, chunks)
    current_document["id"] = document_id
    current_document["name"] = document_name
    selected_document_label.config(text=f"Document: {document_name}")
    status_label.config(text = f"Upload complete - {len(chunks)} chunks stored")

def search_document():
    if current_document["id"] is None:
        messagebox.showwarning("Error", "Please upload a document first.") # If nothing us uploaded then this warning message will be displayed.
        return
    query = search_entry.get().strip()
    if not query:
        messagebox.showerror("Error", "Please enter a query.")
        return
    status_label.config(text = f"Searching...")
    root.update_idletasks()
    query_embedding = model.encode(query)
    cursor = connection.cursor()
    cursor.execute("""
    SELECT chunk_id, page_number, chunk_text, embedding <-> %s AS distance
    FROM chunks 
    where document_id = %s
    ORDER BY distance
    LIMIT 3
    """, (query_embedding, current_document["id"]))
    results = cursor.fetchall()
    results_text.delete(1.0, tk.END)
    for result in results:
        chunk_id = result[0]
        page_number = result[1]
        chunk_text = result[2]
        distance = result[3]
        results_text.insert(tk.END, f"Chunk ID: {chunk_id}, Page Number: {page_number}, Distance: {distance}\n") # This line inserts the chunk ID, page number, and distance into the results_text widget in the GUI. It provides the user with information about the relevant chunks found during the search. tk.END is used to append the text at the end of the existing content in the results_text widget.
        results_text.insert(tk.END, f"Chunk Text:\n{chunk_text}\n")
        results_text.insert(tk.END, "\n\n")
        results_text.insert(tk.END, "=" * 70)
        results_text.insert(tk.END, "\n\n")
    status_label.config(text = f"Search complete - {len(results)} relevant chunks found.")
    cursor.close()

root = tk.Tk() # This line creates the main window of the GUI application using the Tkinter library. The root variable represents the main window and serves as the parent for all other GUI components (widgets) that will be added to the application.
root.title("AI Document Search")
root.geometry("900x700") # The dimension of the window that is to be opened.

title_label = tk.Label(root, text="AI Document Search", font=("Helvetica", 20, "bold")) # This line creates a label widget in the GUI application using Tkinter. The label displays the text "AI Document Search" with a specified font style (Helvetica, size 20, bold). It serves as the title or heading for the application window.
title_label.pack(pady=15) # .pack is a geometry manager in Tkinter that is used to organize and position widgets within the parent window. In this case, it is used to add the title_label widget to the main window (root) and provide vertical padding of 15 pixels (pady=15) around the label for better visual spacing.
upload_button = tk.Button(root, text="Upload PDF", command=upload_pdf, width = 20, height = 2)
upload_button.pack(pady=10)
selected_document_label = tk.Label(root, text="Document : None", font=("Helvetica", 12))
selected_document_label.pack(pady=5)

search_entry = tk.Entry(root, width=80, font=("Helvetica", 12))
search_entry.pack(pady=15)

search_button = tk.Button(root, text="Search", command=search_document, width = 20, height = 2)
search_button.pack(pady=10)

status_label = tk.Label(root, text = "Ready", font=("Helvetica", 12))
status_label.pack(pady=10)

results_text = tk.Text(root, width = 100, height = 20, wrap = tk.WORD)
results_text.pack(padx=15, pady = 10, fill = tk.BOTH, expand = True)

root.mainloop() # This line starts the Tkinter event loop, which is necessary for the GUI application to run and respond to user interactions. It keeps the application window open and listens for events such as button clicks, text entry, and other user actions. The mainloop() method is called on the root window, which is the main application window created earlier. This line effectively starts the GUI application and allows users to interact with it until they close the window.

connection.close()
print("PostgreSQL connection closed.")