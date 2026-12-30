CREATE TABLE documents (
	document_id SERIAL PRIMARY KEY, // The term ‘SERIAL’ automatically starts counting on its own. The rows numbers ‘1’ and ‘2’ is created automatically without the user defining it. And ‘PRIMARY KEY’ makes sure that no two rows share the same number.
	document_name VARCHAR(255) NOT NULL, // This line is responsible for the second column in the table and 'VARCHAR(255)' is given so that we could name the document. And 'NOT NULL' is present so that if we upload a document we HAVE to give a name for the document.
	upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP // This line adds a date of the time of the upload beside the document. Which means that PostgreSQL automatically fills the time and the date of the upload.
);