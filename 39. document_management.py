import os 
import subprocess
import winreg
import tkinter as tk
from tkinter import filedialog, messagebox
import fitz
import psycopg
from pgvector.psycopg  import register_vector
from sentence_transformers import SentenceTransformer
import numpy as np

connection = psycopg.connect(
    dbname = "AI_Document_Search",
    user = "postgres",
    password = os.environ["DB_PASSWORD"],  
    host = "localhost",
    port = "5432"
    )
register_vector(connection)

model = SentenceTransformer("all-MiniLM-L6-v2")

current_document = {
    "id": None,
    "name": None,
    "path" : None
}

def document_exists(connection, document_name):
    with connection.cursor() as cursor:
        cursor.execute("""
        SELECT document_id, file_path FROM documents WHERE document_name = %s
        """, (document_name,)) # document_exists now handles file_path also.
        return cursor.fetchone()

def insert_document(connection, document_name, file_path):
    with connection.cursor() as cursor:
        cursor.execute("""
        INSERT INTO documents (document_name, file_path) VALUES (%s, %s) RETURNING document_id
        """, (document_name, file_path)) # Now the file_path will also be included in the database along with the others.
        document_id = cursor.fetchone()[0] 
        return document_id

def insert_chunk(connection, document_id, chunks):
    with connection.cursor() as cursor:
        for chunk in chunks:
            cursor.execute("""
                INSERT INTO chunks (document_id, page_number, chunk_text, embedding)
                VALUES (%s, %s, %s, %s)
                """, (document_id, chunk['page_number'], chunk['chunk_text'], chunk['embedding']))

def get_all_documents(connection):
    with connection.cursor() as cursor:
        cursor.execute("""
        SELECT document_id, document_name, file_path
        FROM documents
        ORDER BY upload_date DESC
        """)
        documents = cursor.fetchall()
    return documents

def select_existing_document():
    documents = get_all_documents(connection)
    if not documents:
        messagebox.showinfo(
            "No Documents",
            "No Documents have been uploaded yet"
        )
        return
    document_window = tk.Toplevel(root) # Toplevel creates a second window that belongs to the main one. If the  main window closes then the secondary window will close too.
    document_window.title("Select Existing Document") # This will appear in the main window along with upload document and when this is clicked then the secondary window opens.
    document_window.geometry("500x400")
    tk.Label(document_window, 
             text = "Previously Uploaded Documents",
             font = ("Arial", 14, "bold")).pack(pady = 10)
    document_list = tk.Listbox(document_window, width = 55, height = 15, font = ("Arial", 11)) # A Listbox is a clickable list of rows.
    document_list.pack(padx = 10, pady = 10, fill = tk.BOTH, expand = True)
    for document in documents:
        document_list.insert(tk.END, document[1]) # This for loop adds each documents name to the end of it. 
    def choose_document(): # This function is executed when we click the popup buttons. And since this funciton is nested it can see document, document_list and document_window from the surrounding function.
        selection = document_list.curselection() # curselection returns the highlighted row number as a tuple (1, ) if row 1 is clicked. If nothing is clicked then empty tuple counts as a False and the case shows a warning and stops.
        if not selection:
            messagebox.showwarning(
                "No Selection",
                "Please select a document"
            )
            return
        selected_document = documents[selection[0]] # This takes out what is in the first place out of a tuple which is the row number.
        document_id = selected_document[0] # This takes out the first element from the corresponded row number which is the document_id.
        document_name = selected_document[1] # And this takes out the second element which is the document_name.
        pdf_path = selected_document[2] # This takes out the third element which is the file_path.

        if not pdf_path or not os.path.isfile(pdf_path):
            messagebox.showerror(
                "PDF not found",
                "The original pdf file could not be found"
            )
            return
        current_document["id"] = document_id
        current_document["name"] = document_name
        current_document["path"] = pdf_path

        document_label.config(text = f"Selected Document : {document_name}")
        status_label.config(text = f"Selected existing document : {document_name}")
        document_window.destroy()
    tk.Button(document_window, text = "Select Document", command = choose_document, font = ("Arial", 11, "bold")).pack(pady = 10)


def verify_upload(connection, document_id, expected_count):
    with connection.cursor() as cursor:
        cursor.execute("""
        SELECT 
            COUNT(*) AS total_chunks,
            COUNT(embedding) AS embedded_chunks
        FROM chunks
        WHERE document_id = %s
        """, (document_id,))
        total_chunks, embedded_chunks = cursor.fetchone()
    if total_chunks != expected_count:
        raise ValueError("Stored chunk count does not match expected count.")
    if embedded_chunks != expected_count:
        raise ValueError("Some chunks were stored without embeddings.")
    print(
        f"Database verification successful:"
        f"{embedded_chunks}/{expected_count} embeddings stored"
    )
    
def extract_text(pdf_path):
    document = []
    with fitz.open(pdf_path) as pdf:
        for page_number, page in enumerate(pdf):
            document.append({
                "page" : page_number + 1,
                "text" : page.get_text()
            })
    return document

def create_chunks(document):
    chunks = []
    current_chunk = ""
    current_word_count = 0
    chunk_size = 500
    chunk_id = 1

    for page in document:
        page_number = page["page"]
        text = page["text"]
        paragraphs = text.split("\n\n")
        for paragraph in paragraphs:
            words = paragraph.split()
            if not words:
                continue
            if len(words) > chunk_size:
                if current_chunk:
                    chunks.append({
                        "chunk_id": chunk_id,
                        "page_number": page_number,
                        "chunk_text": current_chunk.strip()
                    })
                    chunk_id += 1
                    current_chunk = ""
                    current_word_count = 0
                for i in range(0, len(words), chunk_size):
                    chunk_words = words[i:i + chunk_size]
                    chunks.append({
                        "chunk_id": chunk_id,
                        "page_number": page_number,
                        "chunk_text": " ".join(chunk_words)
                    })
                    chunk_id += 1
                continue
            paragraph_word_count = len(words)

            if current_word_count + paragraph_word_count > chunk_size:
                chunks.append({
                    "chunk_id": chunk_id,
                    "page_number": page_number,
                    "chunk_text": current_chunk.strip()
                })
                chunk_id += 1
                current_chunk = ""
                current_word_count = 0
            current_chunk += paragraph + "\n\n"
            current_word_count += paragraph_word_count
        if current_chunk:
            chunks.append({
                "chunk_id": chunk_id,
                "page_number": page_number,
                "chunk_text": current_chunk.strip()
            })
            chunk_id += 1
            current_chunk = ""
            current_word_count = 0
    return chunks

def generate_embeddings(chunks, model):
    for chunk in chunks:
        embedding = model.encode(chunk["chunk_text"])
        chunk["embedding"] = embedding

    return chunks

def validate_embeddings(chunks):
    if not chunks:
        raise ValueError("No Chunks were generated")
    for index, chunk in enumerate(chunks):
        if not chunk.get("chunk_text", "").strip():
            raise ValueError(
                f"Chunk {index + 1} contain empty text"
            )
        embedding = chunk.get("embedding")
        if embedding is None:
            raise ValueError(
                f"Chunk {index + 1} has no embedding"
            )
        embedding = np.asarray(embedding)

        if embedding.shape != (384, ):
            raise ValueError(
                f"Chunk {index + 1} has an invalid embedding shape"
                f"{embedding.shape}"
            )
        if not np.isfinite(embedding).all():
            raise ValueError(
                f"Chunk {index + 1} contains invalud embedding values."
            )
        chunk["embedding"] = embedding

    print(
        f"Validation Successful."
        f"{len(chunks)} chunks have valid embeddings"
    )
    return True

def validate_query_embedding(query_embedding):
    if query_embedding is None:
        raise ValueError("Query embedding was not generated")
    query_embedding = np.asarray(query_embedding)
    if query_embedding.shape != (384, ):
        raise ValueError(f"Invalid Query embedding shape: {query_embedding.shape}")
    if not np.isfinite(query_embedding).all():
        raise ValueError("Query embedding contains invalid values.")
    return query_embedding

def find_acrobat():
    registry_paths = [
        r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\Acrobat.exe",
        r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\AcroRd32.exe",
    ]

    for registry_path in registry_paths:
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, registry_path) as key:
                acrobat_path, _ = winreg.QueryValueEx(key, "")
                if os.path.isfile(acrobat_path):
                    return acrobat_path
        except FileNotFoundError:
            continue
    return None

def open_pdf_at_page(pdf_path, page_number):
    if not os.path.isfile(pdf_path):
        messagebox.showerror(
            "PDF Not Found", 
            "The selected PDF file could not be found."
        )
        return

    pdf = fitz.open(pdf_path)
    total_pages = len(pdf)
    pdf.close()

    if page_number < 1 or page_number > total_pages:
        messagebox.showerror(
            "Invalid Page Number",
            f"Please enter a page number between 1 and {total_pages}.",
        )
        return

    acrobat_path = find_acrobat()

    if acrobat_path is None:
        messagebox.showerror(
            "Adobe Acrobat Not Found",
            "Adobe Acrobat Reader is not installed on this system.",
        )
        return

    try:
        subprocess.Popen([acrobat_path, f"/A", f"page={page_number}", pdf_path])
    except Exception as error:
        messagebox.showerror(
            "Error Opening PDF",
            f"An error occurred while trying to open the PDF: {error}",
        )
        return

def upload_pdf():
    pdf_path = filedialog.askopenfilename(
        title = "Select a PDF file",
        filetypes = [("PDF files", "*.pdf")]
    )

    if not pdf_path:
        return
    document_name = os.path.basename(pdf_path)

    try:
        existing_document = document_exists(connection, document_name)
        if existing_document:
            document_id = existing_document[0]
            stored_path = existing_document[1]
            if not stored_path or not os.path.isfile(stored_path):
                messagebox.showerror(
                    "PDF not found",
                    "The stored PDF path is missing or the file cannot be found"
                )
                return
            current_document["id"] = document_id
            current_document["name"] = document_name
            current_document["path"] = pdf_path
            document_label.config(text=f"Current Document: {document_name}")
            status_label.config(text=f"Document '{document_name}' already exists in the database.")
            messagebox.showinfo(
                "Document Selected",
                "This Document already exists in the database.\n"
                "Its existing embeddings will be used."
            )
            return
        status_label.config(text=f"Uploading and processing '{document_name}'...")
        root.update_idletasks()
        document = extract_text(pdf_path)
        status_label.config(text=f"Creating chunks for '{document_name}'...")
        chunks = create_chunks(document)

        if not chunks:
            messagebox.showerror(
                "No Text Found",
                "The selected PDF does not contain any extractable text."
            )
            status_label.config(text="Upload failed: No text found in the PDF.")
            return
        status_label.config(text=f"Generating embeddings for '{document_name}'...")
        root.update_idletasks()

        chunks = generate_embeddings(chunks, model)
        status_label.config(text = "Validating generated embeddings")
        root.update_idletasks()

        validate_embeddings(chunks)

        status_label.config(text=f"Storing '{document_name}' in the database...")
        root.update_idletasks()

        document_id = insert_document(connection, document_name, pdf_path) # This step now also adds pdf_path.
        insert_chunk(connection, document_id, chunks)
        verify_upload(connection, document_id, len(chunks))
        connection.commit() 
        current_document["id"] = document_id
        current_document["name"] = document_name
        current_document["path"] = pdf_path
        document_label.config(text=f"Current Document: {document_name}")
        status_label.config(text=f"Upload complete: '{document_name}")
        messagebox.showinfo(
            "Upload Complete",
            f"Document '{document_name}' has been uploaded and processed successfully."
        )

    except Exception as error:
        connection.rollback()
        status_label.config(text=f"Upload failed: {error}")
        messagebox.showerror(
            "Upload Failed",
            f"An error occurred while uploading the document: {error}"
        )

def search_document():
    if current_document["id"] is None:
        messagebox.showwarning(
            "No Document Selected",
            "Please upload or select a document before searching."
        )
        return
    query = search_entry.get().strip()
    if not query:
        messagebox.showerror(
            "Empty Query",
            "Please enter a search query."
        )
        return
    try:
        results_text.delete("1.0", tk.END)
        status_label.config(text=f"Searching for '{query}'...")
        root.update_idletasks()
        query_embedding = model.encode(query)
        query_embedding = validate_query_embedding(query_embedding)
        with connection.cursor() as cursor:
            cursor.execute("""
            SELECT chunk_id, page_number, chunk_text, embedding <-> %s AS distance
            FROM chunks 
            WHERE document_id = %s
            AND embedding IS NOT NULL
            ORDER BY distance
            LIMIT 3
            """, (query_embedding, current_document["id"]))
            results = cursor.fetchall()
        if not results:
            results_text.insert(tk.END, "No matching results found.")
            status_label.config(text=f"Search Completed")
            return

        for index, result in enumerate(results):
            chunk_id = result[0]
            page_number = result[1]
            chunk_text = result[2]
            distance = result[3]

            results_text.insert(tk.END, f"Result {index + 1}:\n | Chunk ID : {chunk_id} | ")
            result_tag = f"page_link({index})"
            results_text.insert(tk.END, f"Page Number : {page_number}", result_tag)

            results_text.tag_configure(result_tag, foreground="blue", underline=True)

            results_text.tag_bind(result_tag, "<Button-1>", lambda event, page=page_number, path = current_document["path"]:open_pdf_at_page(path, page)) 

            results_text.tag_bind(result_tag, "<Enter>", lambda event: results_text.config(cursor="hand2")) 
            results_text.tag_bind(result_tag, "<Leave>", lambda event: results_text.config(cursor="")) 

            results_text.insert(tk.END, f"\nDistance: {distance}\n") 
            results_text.insert(tk.END, f"Chunk Text:\n{chunk_text}\n")
            results_text.insert(tk.END, "\n" + "-" * 70 + "\n\n")

        status_label.config(text=f"Search Completed Successfully.") 
    except Exception as error:
        status_label.config(text=f"Search failed: {error}")
        messagebox.showerror(
            "Search Failed",
            f"An error occurred while searching the document: {error}"
        )


root = tk.Tk() 
root.title("AI Document Search")
root.geometry("900x700")

upload_button = tk.Button(root, text="Upload PDF", command=upload_pdf, font = ("Arial", 12, "bold")) 
upload_button.pack(pady=10)

select_button = tk.Button(root, text="Select Existing Document",  command  = select_existing_document, font = ("Arial", 12, "bold"))
select_button.pack(pady = 5)

document_label = tk.Label(root, text="Current Document: None", font=("Arial", 12)) 
document_label.pack(pady=5)

search_entry = tk.Entry(root, width = 70, font = ("Arial", 12)) 
search_entry.pack(pady=10)

search_button = tk.Button(root, text="Search", command=search_document, font = ("Arial", 12, "bold")) 
search_button.pack(pady=5)

results_frame = tk.Frame(root) 
results_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)

scrollbar = tk.Scrollbar(results_frame) 

scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

results_text = tk.Text(results_frame, wrap = tk.WORD, font = ("Arial", 12), yscrollcommand=scrollbar.set) 

results_text.pack(side = tk.LEFT, fill=tk.BOTH, expand=True)
scrollbar.config(command=results_text.yview) 

status_label = tk.Label(root, text="Ready", font = ("Arial", 12))
status_label.pack(pady=5)

def close_application():
    connection.close()
    root.destroy() 

root.protocol("WM_DELETE_WINDOW", close_application)

root.mainloop()