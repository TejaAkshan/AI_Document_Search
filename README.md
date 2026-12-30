

# AI Document Search

A Python-based PDF search application that uses semantic search to find relevant information from documents.

## About the Project

The main idea behind this project was to develop a tool that could search through PDF documents and retrieve relevant information based on what the user searches for.

Initially, I wanted to build something that could understand the relationship between words rather than simply checking whether the exact word exists in a document.

For example, if a user searches for **"hot"**, the application should ideally be able to retrieve sentences discussing fire, flames, or heat, even if the exact word "hot" is not present.

I started by implementing a basic keyword-based search system using Python. However, I realised that this approach had limitations because it mainly depended on exact word matches.

This led me to explore text chunking, embeddings, vector databases, and semantic search.

## How the Project Developed

I built the project step by step, starting with basic text extraction and gradually moving towards semantic search.

### 1. PDF Text Extraction

I used PyMuPDF (`fitz`) to extract text from PDF documents.

### 2. Text Processing and Keyword Search

Initially, I implemented:
- Text tokenization.
- Text cleaning.
- Sentence indexing.
- Keyword-based search.
- A scoring system to rank sentences based on matching words.

This helped me understand how a basic search engine works.

### 3. Text Chunking

Instead of processing an entire document as one large piece of text, I started dividing it into smaller chunks.

I experimented with different splitting approaches and eventually moved towards paragraph-based chunking, with a target chunk size of approximately 500 words.

I also maintained page numbers so that the application could identify where the retrieved information came from.

### 4. Embedding Generation

To move beyond exact keyword matching, I integrated the pre-trained Sentence Transformer model:

`all-MiniLM-L6-v2`

The model converts text chunks into numerical vector representations.

Each embedding contains 384 dimensions.

This allows the application to compare the meaning of a search query with the meaning of stored document chunks.

### 5. Vector Database

I initially explored FAISS for vector similarity search. However, the final application uses PostgreSQL with the pgvector extension.

The database stores document information, extracted chunks, page numbers, and their corresponding embeddings.

### 6. Desktop Application

Finally, I developed a graphical user interface using Python's Tkinter library.

The GUI allows users to upload documents, switch between documents, search for information, and open the original PDF at the page containing the retrieved content.

## Features

- Upload PDF documents.
- Extract text from PDF files.
- Divide extracted text into smaller chunks.
- Generate embeddings using Sentence Transformers.
- Store document information and embeddings in PostgreSQL.
- Perform semantic similarity searches.
- Retrieve the three closest matching chunks.
- Display the page number associated with each result.
- Open the original PDF directly at the relevant page in Adobe Acrobat.
- Switch between uploaded documents.

## How the Application Works

The general workflow is:

1. The user uploads a PDF document.
2. The application extracts its text using PyMuPDF.
3. The extracted text is divided into smaller chunks.
4. Each chunk is converted into a 384-dimensional embedding.
5. The document information, chunks, page numbers, and embeddings are stored in PostgreSQL.
6. When the user enters a search query, the same embedding model converts the query into a vector.
7. PostgreSQL and pgvector compare the query vector with the stored chunk vectors.
8. The application retrieves the three closest matching chunks.
9. The user can click on a result's page number to open the corresponding page in the original PDF.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| PyMuPDF | PDF text extraction |
| Sentence Transformers | Embedding generation |
| all-MiniLM-L6-v2 | Pre-trained embedding model |
| PostgreSQL | Database management |
| pgvector | Vector storage and similarity search |
| NumPy | Numerical operations |
| Tkinter | Desktop GUI |
| psycopg | PostgreSQL connectivity |

## Project Structure

The project contains the numbered Python and SQL files that I used during development, along with the final application.

```text
AI_Document_Search/
│
├── 01_....py
├── 02_....py
├── ...
├── 38_....sql
├── 39_document_management.py
│
├── main.py
├── README.md
├── requirements.txt
└── .gitignore
```

The numbered files represent the development process, while `main.py` contains the final application.

## Installation and Setup

### 1. Clone the Repository

```bash
git clone <repository-url>
cd AI_Document_Search
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 4. Install and Configure PostgreSQL

The project was developed using PostgreSQL 17.

Install PostgreSQL and open pgAdmin.

Create a database named:

```sql
CREATE DATABASE "AI_Document_Search";
```

### 5. Install pgvector

The pgvector extension must be installed before it can be enabled in PostgreSQL.

On my Windows setup, I built pgvector from its source code using the Windows build instructions.

The version used during development was `v0.8.6`.

After installing the extension files, connect to the `AI_Document_Search` database in pgAdmin and execute:

```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

### 6. Create the Database Tables

Execute the table creation SQL statements in the following order:

**First, create the documents table:**

```sql
CREATE TABLE documents (
    document_id SERIAL PRIMARY KEY,
    document_name VARCHAR(255) NOT NULL,
    upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**Next, create the chunks table:**

```sql
CREATE TABLE chunks (
    chunk_id SERIAL PRIMARY KEY,
    document_id INTEGER NOT NULL,
    page_number INTEGER NOT NULL,
    chunk_text TEXT NOT NULL,

    CONSTRAINT fk_document
        FOREIGN KEY (document_id)
        REFERENCES documents(document_id)
        ON DELETE CASCADE
);
```

**Add the embedding column:**

```sql
ALTER TABLE chunks
ADD COLUMN embedding VECTOR(384);
```

**Finally, add the file path column:**

```sql
ALTER TABLE documents
ADD COLUMN file_path TEXT;
```

These statements represent the final database structure used by the application.

### 7. Configure the Database Password

The application reads the PostgreSQL password from an environment variable called `DB_PASSWORD`.

On Windows Command Prompt:

```cmd
set DB_PASSWORD=your_postgresql_password
```

Replace the placeholder with your actual PostgreSQL password.

This command applies to the current terminal session. Set the environment variable persistently if you want it available in future sessions.

### 8. Run the Application

After completing the database setup:

```bash
python main.py
```

The Tkinter application should launch.

**Note:** Adobe Acrobat is required for the PDF page-opening functionality.

## Things I Explored but Haven't Implemented Yet

During development, I also explored integrating a locally running language model through LM Studio.

I considered adding a keyboard shortcut that would open a small chat interface and allow users to ask questions about their documents.

However, I decided to keep these features outside the scope of the current version and focus on completing the document ingestion and semantic search pipeline first.

## Future Improvements

Some improvements I would like to explore in the future include:

- Integrating a local LLM for more detailed answers based on retrieved document content.
- Improving the chunking strategy.
- Exploring additional embedding models.
- Improving the desktop interface.
- Supporting more document formats.

## Conclusion

This project started as a simple PDF keyword search program and gradually developed into a semantic document search application.

While building it, I got to work with PDF text extraction, text processing, embeddings, vector databases, SQL, and desktop application development.

More importantly, this project helped me understand how the different components of a document search system work together, rather than simply using an existing search library to do everything.

