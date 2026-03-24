"""Tests for Stage 2 structure splitting."""

from src.ingestion.layout_models import LayoutBlock, LayoutBlockType, LayoutDocument, LayoutPage
from src.ingestion.structure_splitter import StructureSplitter


def make_layout_document(*pages: list[LayoutBlock]) -> LayoutDocument:
    """Create a minimal layout document for splitter tests."""
    layout_pages = [
        LayoutPage(page_number=index, blocks=blocks)
        for index, blocks in enumerate(pages, start=1)
    ]
    return LayoutDocument(
        file_path="/tmp/layout.pdf",
        file_type="pdf",
        pages=layout_pages,
    )


class TestStructureSplitter:
    """Tests for node generation and chunking behavior."""

    def test_generate_node_id_is_deterministic_and_contains_page_index(self):
        splitter = StructureSplitter()

        first = splitter.generate_node_id("same text", 2, 3)
        second = splitter.generate_node_id("same text", 2, 3)

        assert first == second
        assert first.startswith("node_2_3_")

    def test_split_text_creates_multiple_chunks_for_long_input(self):
        splitter = StructureSplitter(chunk_size=12, chunk_overlap=2, min_chunk_size=4)

        chunks = splitter.split_text("alpha beta gamma delta epsilon zeta")

        assert len(chunks) > 1
        assert all(chunk.strip() for chunk in chunks)

    def test_split_text_keeps_small_tail_chunk_instead_of_dropping_it(self):
        """The final short remainder should still survive chunking."""
        splitter = StructureSplitter(chunk_size=10, chunk_overlap=0, min_chunk_size=5)

        chunks = splitter.split_text("abcdefghijABCDEFGHIJxyz")

        assert chunks[-1].endswith("xyz")
        assert "".join(chunks).endswith("xyz")

    def test_split_text_does_not_start_next_chunk_mid_identifier(self):
        splitter = StructureSplitter(chunk_size=38, chunk_overlap=10, min_chunk_size=10)

        text = "aaaaa bbbbb ccccc ddddd event_state fffff ggggg hhhhh"
        chunks = splitter.split_text(text)

        assert len(chunks) > 1
        assert chunks[1].startswith("event_state")
        assert not chunks[1].startswith("vent_state")

    def test_split_document_propagates_file_metadata_and_page_numbers(self):
        splitter = StructureSplitter(chunk_size=100, chunk_overlap=0, min_chunk_size=1)
        document = make_layout_document(
            [
                LayoutBlock(block_type=LayoutBlockType.PARAGRAPH, text="第一页内容", page_number=1),
            ],
            [
                LayoutBlock(block_type=LayoutBlockType.PARAGRAPH, text="第二页内容", page_number=2),
            ],
        )

        collection = splitter.split_document(document)

        assert collection.file_path == "/tmp/layout.pdf"
        assert collection.file_type == "pdf"
        assert len(collection.nodes) == 2
        assert [node.page_number for node in collection.nodes] == [1, 2]
        assert all(node.file_path == "/tmp/layout.pdf" for node in collection.nodes)
        assert all(node.file_type == "pdf" for node in collection.nodes)

    def test_split_document_does_not_drop_tail_text_from_long_block(self):
        splitter = StructureSplitter(chunk_size=10, chunk_overlap=0, min_chunk_size=5)
        document = make_layout_document(
            [
                LayoutBlock(
                    block_type=LayoutBlockType.PARAGRAPH,
                    text="abcdefghijABCDEFGHIJxyz",
                    page_number=1,
                ),
            ],
        )

        collection = splitter.split_document(document)
        combined = "".join(node.text for node in collection.nodes)

        assert "xyz" in combined
