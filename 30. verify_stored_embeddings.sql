SELECT
    chunk_id,
    document_id,
    page_number,
    embedding IS NOT NULL AS has_embedding
FROM chunks
ORDER BY chunk_id;