import psycopg
import os

connection = psycopg.connect(
    dbname = "AI_Document_Search",
    user = "postgres",
    password = os.environ["DB_PASSWORD"],
    host = "localhost",
    port = "5432"
)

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
    print(f"Document '{document_name}' inserted successfully!")
    print(f"Document ID : {document_id}")
    cursor.close()
    return document_id

def insert_chunks(connection, document_id, chunks):
    cursor = connection.cursor()

    for chunk in chunks:
        cursor.execute("""
        INSERT INTO CHUNKS (document_id, page_number, chunk_text)
        VALUES (%s, %s, %s)
        """, (document_id, chunk["chunk_id"], chunk["page"], chunk["text"]))
    connection.commit()
    cursor.close()
    print(f"{len(chunks)} Chunks inserted successfully")


connection.close()