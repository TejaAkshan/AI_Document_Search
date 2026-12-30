import fitz

def extract_text():
    pdf = fitz.open(r"C:\Users\tejaa\Desktop\Coding\VS CODE\Coding_Programs\Python Programs\AI_Document_Search\Quantum.pdf") 
    full_text = ""
    for page in pdf: 
        full_text += page.get_text()
    pdf.close()
    return full_text  

def search_word(index):
    find = input("Enter the word you want to search: ").lower()
    if find in index:
        print("\nResults : \n") # The output is formatted to display the sentences containing the searched word, along with a separator line for better readability.
        for sentence in index[find]:
            print(sentence)
            print("-" * 50)
    else:
        print(f"The word '{find}' is not present in the text.")

def get_sentences(text):
    sentences = text.split(".") # The text is split in order to display the sentences at the end.
    return sentences

def build_sentences(sentences):
    index = {}
    for sentence in sentences:
        words = sentence.split() # Words are split from already split sentences.
        for word in words:
            word = word.lower()
            word = word.replace('.', '') 
            word = word.replace(',', '') 
            word = word.replace('!', '') 
            word = word.replace('?', '') 
            word = word.replace(';', '') 
            word = word.replace(':', '') 
            if word not in index:
                index[word] = [] # If the word is new then an array is created to store the sentences in which the word is present.
            index[word].append(sentence.strip())
    return index

text = extract_text()
sentences = get_sentences(text)
split_sentences_index = build_sentences(sentences)
search_word(split_sentences_index)