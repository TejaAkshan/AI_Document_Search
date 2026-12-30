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
    find = input("Enter the word you want to search: ")
    if find in index: # We are finding the word in the index dictionary and if it is present, we are printing the number of occurrences of that word in the text.
        print(f"The word '{find}' is present in the text and it occurs {index[find]} times.")
    else:
        print(f"The word '{find}' is not present in the text.")
text = extract_text()
tokens = tokenize_text(text)
index = build_index(tokens)
search_word(index)