import fitz

def extract_text():
    pdf = fitz.open(r"C:\Users\tejaa\Desktop\Coding\VS CODE\Coding_Programs\Python Programs\AI_Document_Search\Quantum.pdf")
    full_text = ""
    for page in pdf: 
        full_text += page.get_text() 
    pdf.close()
    return full_text 

def tokenize_text(text):
    tokens = text.split() # This function will split the text into individual words or tokens based on whitespace. It will return a list of tokens that can be used for further processing or analysis.
    return tokens

text = extract_text()
tokens = tokenize_text(text) # Is used to split the text into individual words or tokens, which can be useful for further processing or analysis.
print(tokens)