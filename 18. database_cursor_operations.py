import psycopg
import os

connection = psycopg.connect(
    dbname = "AI_Document_Search",
    user = "postgres",
    password = os.environ["DB_PASSWORD"],
    host = "localhost",
    port = "5432"
)

cursor = connection.cursor()

cursor.execute("""
INSERT INTO documents (document_name) VALUES ('Quantum.pdf')""")

connection.commit()
print("Document inserted successfully!")
cursor.close()
connection.close()