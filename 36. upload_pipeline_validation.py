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
        SELECT document_id FROM documents WHERE document_name = %s
        """, (document_name,))
        return cursor.fetchone()

def insert_document(connection, document_name):
    with connection.cursor() as cursor:
        cursor.execute("""
        INSERT INTO documents (document_name) VALUES (%s) RETURNING document_id
        """, (document_name,))
        document_id = cursor.fetchone()[0] # We removed connection.commit() here because we dont want to permanently save the document record before its chunks have been successfully inserted.
        return document_id

def insert_chunk(connection, document_id, chunks):
    with connection.cursor() as cursor:
        for chunk in chunks:
            cursor.execute("""
                INSERT INTO chunks (document_id, page_number, chunk_text, embedding)
                VALUES (%s, %s, %s, %s)
                """, (document_id, chunk['page_number'], chunk['chunk_text'], chunk['embedding'])) # We removed connection.commit() here too so that now both the functions can run inside the same database transaction. We want to commit only after the document and all its chunks are inserted successfully.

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

def validate_embeddings(chunks): # This is the new function from the previous code which basically checks if all the embeddings have been uploaded and everything is there. If anything is missing then the program will display an error.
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

def upload_pdf(): # The operation of this function is still the same except that now pretty much everything is inside 'try' so now any error becomes a poopup instead of a silent failure.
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

        document_id = insert_document(connection, document_name)
        insert_chunk(connection, document_id, chunks)
        verify_upload(connection, document_id, len(chunks))
        connection.commit() # We put commit() at the end of the program so that the program can check through the embeddings and if there are any missing embeddings then it can overwrite them.
        current_document["id"] = document_id
        current_document["name"] = document_name
        current_document["path"] = pdf_path
        document_label.config(text=f"Current Document: {document_name}") # This updates the label in the GIU to show the updated PDF that is uploaded. config() changes an existing widget's properties.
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
        with connection.cursor() as cursor:
            cursor.execute("""
            SELECT chunk_id, page_number, chunk_text, embedding <-> %s AS distance
            FROM chunks 
            WHERE document_id = %s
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
            result_tag = f"page_link({index})" # Unique tag for each result. Unique tags are necessary because results may refer to a different page. Hence we need to associate the correct click action with each one.
            results_text.insert(tk.END, f"Page Number : {page_number}", result_tag) # This inserts the page number with a unique tag that allows us to bind a click event to it.

            results_text.tag_configure(result_tag, foreground="blue", underline=True) # This configures the tag to make the page number look like a clickable link.

            results_text.tag_bind(result_tag, "<Button-1>", lambda event, page=page_number, path = current_document["path"]:open_pdf_at_page(path, page)) # tag_bind attaches an event, <Button-1> is the left mouse click event, and lambda creates a small function that calls open_pdf_at_page with the correct page number and PDF path when the page number is clicked, event recieves the Tkinters mouse event information.

            results_text.tag_bind(result_tag, "<Enter>", lambda event: results_text.config(cursor="hand2")) # When the mouse enters the area of the page number, the cursor changes to a hand to indicate that it is clickable.

            results_text.tag_bind(result_tag, "<Leave>", lambda event: results_text.config(cursor="")) # And when the mouse is not hovering over the page number, then the cursor changes to normal.

            results_text.insert(tk.END, f"\nDistance: {distance}\n") # Inserts the similarity distance between the query and the text found.
            results_text.insert(tk.END, f"Chunk Text:\n{chunk_text}\n") # Inserts the text of the chunk that was found in the database.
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

document_label = tk.Label(root, text="Current Document: None", font=("Arial", 12)) 
document_label.pack(pady=5)

search_entry = tk.Entry(root, width = 70, font = ("Arial", 12)) 
search_entry.pack(pady=10)

search_button = tk.Button(root, text="Search", command=search_document, font = ("Arial", 12, "bold")) 
search_button.pack(pady=5)

results_frame = tk.Frame(root) # This creates a frame that will contain the search results. A frame is a container widget that can hold other widgets.
results_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)

scrollbar = tk.Scrollbar(results_frame) 

scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

results_text = tk.Text(results_frame, wrap = tk.WORD, font = ("Arial", 12), yscrollcommand=scrollbar.set) # This creates a text widget that will display the search results. The wrap=tk.WORD option ensures that words are not split across lines. The yscrollcommand=scrollbar.set option links the scrollbar to the text widget so that we can scroll through the text.

results_text.pack(side = tk.LEFT, fill=tk.BOTH, expand=True)
scrollbar.config(command=results_text.yview) 

status_label = tk.Label(root, text="Ready", font = ("Arial", 12))
status_label.pack(pady=5)

def close_application():
    connection.close()
    root.destroy() 

root.protocol("WM_DELETE_WINDOW", close_application)

root.mainloop()