import fitz

def extract_text():
    pdf = fitz.open(r"C:\Users\tejaa\Desktop\Coding\VS CODE\Coding_Programs\Python Programs\AI_Document_Search\Quantum.pdf") 
    full_text = ""
    for page in pdf: 
        full_text += page.get_text()
    pdf.close()
    return full_text  

def tokenize_text(text):
    tokens = text.split() 
    return tokens

def build_index(tokens): 
    index = {}
    for word in tokens:
        if word in index:
            index[word] += 1
        else:
            index[word] = 1
    return index

def search_word(index):
    find = input("Enter the word you want to search: ").lower() # Convert the input word to lowercase to match the cleaned tokens
    if find in index:
        print(f"The word '{find}' is present in the text and it occurs {index[find]} times.")
    else:
        print(f"The word '{find}' is not present in the text.")

def clean_text(tokens):
    cleaned = []
    for word in tokens:
        word = word.lower() # Convert the word to lowercase to ensure uniformity
        word = word.replace('.', '') # Remove punctuation from the word
        word = word.replace(',', '') # Remove punctuation from the word
        word = word.replace('!', '') # Remove punctuation from the word
        word = word.replace('?', '') # Remove punctuation from the word
        word = word.replace(';', '') # Remove punctuation from the word
        word = word.replace(':', '') # Remove punctuation from the word
        cleaned.append(word)
    return cleaned
text = extract_text()
tokens = tokenize_text(text)
clean_tokens_list = clean_text(tokens)
index = build_index(clean_tokens_list)
search_word(index)