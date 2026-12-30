import fitz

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
                chunks.append({"Chunk ID": chunk_id, "page": current_page, "text": current_chunk.strip()}) 
                chunk_id += 1
                current_chunk = paragraph + "\n\n" 
                current_word_count = paragraph_word_count
                current_page = page_number
    if current_chunk: 
        chunks.append({"Chunk ID": chunk_id, "page": current_page, "text": current_chunk.strip()})
    return chunks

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
for chunk in chunks:
    print(chunk)
    print("-" * 50)