import fitz
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np

model = SentenceTransformer("all-MiniLM-L6-v2")

def extract_text():
    pdf = fitz.open(r"C:\Users\tejaa\Desktop\Coding\VS CODE\Coding_Programs\Python Programs\AI_Document_Search\Quantum.pdf") 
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
    return results
    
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

document = extract_text()
chunks = create_chunks(document)   
chunks = generate_embeddings(chunks) 
index = create_vector_index(chunks)
query = input("What do you want to find: ")
results = retrieve_chunks(query, model, index, chunks)
prompt = build_prompt(query, results)
print(prompt)