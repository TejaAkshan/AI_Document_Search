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

def search_word(index):
    find = input("Enter the word you want to search: ").lower()
    search_words = find.split()
    scores = {}
    for word in search_words:
        if word in index: 
            for sentence in index[word]:
                if sentence in scores:
                    scores[sentence] += 1
                else:
                    scores[sentence] = 1
    sorted_scores = sorted(scores.items(), key = lambda item:item[1], reverse = True) 
    print("\n Results : \n")

    for sentence, score in sorted_scores:
        print(f"Score: {score}")
        print(sentence)
        print("-" * 50)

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
    query_embedding = model.encode(query) # This line generates an embedding for the input query using the pre-trained model. The model.encode() function takes the query text as input and returns a numerical representation (embedding) of that text, capturing its semantic meaning.
    query_embedding = np.array([query_embedding]).astype("float32") # This line converts the input that is given and converts it into a matrix to use the same idea as converting chunks into a vector.
    distances, indices = index.search(query_embedding, k) # This line searches 3 closest vectors when compared with the input that is given
    results = [] # Places the closest obtained things into this matrix
    for i in indices[0]:
        results.append(chunks[i])
        return results
    
def build_chunk_index(chunks):
    index = {}
    for chunk in chunks:
        sentences = chunk.split(". ")
        for sentence in sentences:
            words = sentence.split()
            for word in words:
                word = word.lower()
                word = word.replace('.', '') 
                word = word.replace(',', '') 
                word = word.replace('!', '') 
                word = word.replace('?', '') 
                word = word.replace(';', '') 
                word = word.replace(':', '') 
                if word not in index:
                    index[word] = []
                index[word].append(chunk.strip())
    return index

document = extract_text()
chunks = create_chunks(document)   
chunks = generate_embeddings(chunks) 
index = create_vector_index(chunks)
query = input("What do you want to find: ")
results = retrieve_chunks(query, model, index, chunks)
print("\n Retrieve Chunks: \n")
for chunk in results:
    print("Chunk ID:", chunk["chunk_id"])
    print("Page Number:", chunk["page"])
    print(chunk["text"])
    print("-" * 80)