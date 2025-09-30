from app.ingest.chunker import TokenChunker
from app.ingest.models import ParsedDocument, ParsedDocumentSection


def test_chunker_respects_overlap():
    section_text = " ".join(str(i) for i in range(100))
    document = ParsedDocument(
        source_name="dummy",
        mime_type="text/plain",
        sections=[ParsedDocumentSection(text=section_text, metadata={})],
    )
    chunker = TokenChunker(chunk_size=20, chunk_overlap=5)
    chunks = chunker.chunk_document(document)
    assert chunks, "chunks should not be empty"
    # ensure chunk texts overlap by checking first token of consecutive chunks appears previously
    first_chunk_tokens = chunks[0].text.split()
    second_chunk_tokens = chunks[1].text.split()
    assert first_chunk_tokens[-5:] == second_chunk_tokens[:5]
