CREATE TABLE chunks (
	chunk_id SERIAL PRIMARY KEY, /*Creating a chunk_id for the text in the chunks which automatically increments.*/ 
	document_id INTEGER NOT NULL, /* This line makes sure that the id of the document cannot be empty.*/
	page_number INTEGER NOT NULL, 
	chunk_text TEXT NOT NULL, /* This line makes sure that every document is named before uploading the document.*/

	CONSTRAINT fk_document
		FOREIGN KEY (document_id)
		REFERENCES documents(document_id)
		ON DELETE CASCADE
);