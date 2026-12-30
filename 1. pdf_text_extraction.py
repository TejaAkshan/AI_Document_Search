import fitz

def extract_text():
    pdf = fitz.open("Quantum.pdf") # fitz.open() is the function to open the pdf file just like the open() function in python
    full_text = ""
    for page in pdf: # This loop will iterate through all the pages of the pdf file
        full_text += page.get_text() # This function will extract the text from the page and add it to the full_text variable
    pdf.close()
    return full_text # Since the full_text is declared inside the function, we need to return it so that we can use it outside the function
text = extract_text() # Now we are using the returned text from full_text to print it outside the function
print(text)