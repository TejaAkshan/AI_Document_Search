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

def build_index(tokens): # This function will create an index of the tokens, which is a dictionary where the keys are the unique words and the values are the number of occurrences of each word in the text. This can be useful for searching and analyzing the text.
    index = {}
    for word in tokens:
        if word in index:
            index[word] += 1
        else:
            index[word] = 1
    return index

text = extract_text()
tokens = tokenize_text(text)
index = build_index(tokens)
print(index)