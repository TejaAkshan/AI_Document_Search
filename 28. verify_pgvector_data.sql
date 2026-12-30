SELECT
    chunk_id,
    page_number,
    chunk_text,
    embedding
FROM chunks
WHERE embedding is NOT NULL
LIMIT 1;