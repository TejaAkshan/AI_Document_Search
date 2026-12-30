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
    search_words = find.split() # We are splitting the input to be able to search for multiple words at once
    scores = {}
    for word in search_words:
        if word in index: # If a word from the input is found in the index then
            for sentence in index[word]: # We are iterating through the sentences in which the word is present and we are adding a score to each sentence based on how many times the word is present in that sentence.
                if sentence in scores:
                    scores[sentence] += 1
                else:
                    scores[sentence] = 1
    sorted_scores = sorted(scores.items(), key = lambda item:item[1], reverse = True) # We convert the dictionary into a tuple to compare eachother and then we sort them, and to let the compiler know what to compare we are using key = lambda item:item[1] to compare the second element of the tuple, which is the score. We are also using reverse = True to sort them in descending order.
    print("\n Results : \n")

    for sentence, score in sorted_scores:
        print(f"Score: {score}")
        print(sentence)
        print("-" * 50)

def get_sentences(text):
    sentences = text.split(".") 
    return sentences

def build_sentences(sentences):
    index = {}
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
            index[word].append(sentence.strip())
    return index

text = extract_text()
sentences = get_sentences(text)
split_sentences_index = build_sentences(sentences)
search_word(split_sentences_index)