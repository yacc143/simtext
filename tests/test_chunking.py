"""Unit tests for text chunking functionality."""

import pytest
from src.simtext.analyzer import split_into_paragraphs, split_into_sentences, TextChunk


def test_split_into_paragraphs_single_paragraph():
    """Test splitting text with a single paragraph."""
    text = "This is line 1.\nThis is line 2.\nThis is line 3."
    file_path = "test.txt"
    
    chunks = split_into_paragraphs(text, file_path)
    
    assert len(chunks) == 1
    assert chunks[0].line_number == 1
    assert chunks[0].content == text
    assert chunks[0].source_file == file_path
    assert chunks[0].chunk_type == 'paragraph'


def test_split_into_paragraphs_multiple_paragraphs():
    """Test splitting text with multiple paragraphs."""
    text = """First paragraph line 1.
First paragraph line 2.

Second paragraph line 4.
Second paragraph line 5.

Third paragraph line 7."""
    file_path = "test.txt"
    
    chunks = split_into_paragraphs(text, file_path)
    
    assert len(chunks) == 3
    
    # First paragraph should start at line 1
    assert chunks[0].line_number == 1
    assert "First paragraph line 1" in chunks[0].content
    assert "First paragraph line 2" in chunks[0].content
    
    # Second paragraph should start at line 4 (after empty line)
    assert chunks[1].line_number == 4
    assert "Second paragraph line 4" in chunks[1].content
    assert "Second paragraph line 5" in chunks[1].content
    
    # Third paragraph should start at line 7
    assert chunks[2].line_number == 7
    assert "Third paragraph line 7" in chunks[2].content


def test_split_into_paragraphs_with_empty_lines():
    """Test handling of multiple empty lines between paragraphs."""
    text = """Paragraph 1.


Paragraph 2.



Paragraph 3."""
    file_path = "test.txt"
    
    chunks = split_into_paragraphs(text, file_path)
    
    assert len(chunks) == 3
    assert chunks[0].line_number == 1
    assert chunks[1].line_number == 4  # After two empty lines
    assert chunks[2].line_number == 8  # After three empty lines


def test_split_into_sentences_simple():
    """Test splitting text into sentences."""
    text = "First sentence. Second sentence! Third sentence?"
    file_path = "test.txt"
    
    chunks = split_into_sentences(text, file_path)
    
    assert len(chunks) == 3
    assert chunks[0].content.strip() == "First sentence."  # Include punctuation
    assert chunks[0].line_number == 1
    assert chunks[1].content.strip() == "Second sentence!"  # Include punctuation
    assert chunks[1].line_number == 1
    assert chunks[2].content.strip() == "Third sentence?"  # Include punctuation
    assert chunks[2].line_number == 1


def test_split_into_sentences_multiline():
    """Test splitting sentences across multiple lines."""
    text = """First sentence on line 1. Second sentence
continues on line 2. Third sentence
spans multiple
lines and ends here."""
    file_path = "test.txt"
    
    chunks = split_into_sentences(text, file_path)
    
    assert len(chunks) == 3
    assert chunks[0].line_number == 1
    assert chunks[1].line_number == 1  # Starts on line 1, continues to line 2
    assert chunks[2].line_number == 2  # Starts around line 2


def test_split_into_sentences_filters_short():
    """Test that very short sentences are filtered out."""
    text = "This is a long enough sentence. No. This is also long enough!"
    file_path = "test.txt"
    
    chunks = split_into_sentences(text, file_path)
    
    # Should only get the long sentences, "No" should be filtered out
    assert len(chunks) == 2
    assert "This is a long enough sentence" in chunks[0].content
    assert "This is also long enough" in chunks[1].content


def test_edge_case_empty_text():
    """Test handling of empty text."""
    text = ""
    file_path = "test.txt"
    
    para_chunks = split_into_paragraphs(text, file_path)
    sent_chunks = split_into_sentences(text, file_path)
    
    assert len(para_chunks) == 0
    assert len(sent_chunks) == 0


def test_edge_case_only_whitespace():
    """Test handling of text with only whitespace."""
    text = "\n\n   \n\n"
    file_path = "test.txt"
    
    para_chunks = split_into_paragraphs(text, file_path)
    sent_chunks = split_into_sentences(text, file_path)
    
    assert len(para_chunks) == 0
    assert len(sent_chunks) == 0


def test_realistic_document():
    """Test with a realistic document structure."""
    text = """# Document Title

This is the introduction paragraph.
It spans multiple lines and provides context.

## Section 1

First section paragraph. It contains important information.

Second section paragraph. More details here.

## Section 2

Final paragraph with conclusions."""
    file_path = "doc.md"
    
    chunks = split_into_paragraphs(text, file_path)
    
    # Should identify separate paragraphs correctly
    assert len(chunks) >= 4  # Title, intro, sections
    
    # Check that line numbers increase appropriately
    for i in range(1, len(chunks)):
        assert chunks[i].line_number > chunks[i-1].line_number
    
    # Verify content makes sense
    assert "Document Title" in chunks[0].content
    assert "introduction paragraph" in chunks[1].content


def test_split_into_sentences_precise_line_counting():
    """Test precise line number counting for sentences."""
    text = """First sentence on line 1. Second sentence on line 1.
Third sentence on line 2. Fourth sentence
spans line 2 and 3."""
    file_path = "test.txt"
    
    chunks = split_into_sentences(text, file_path)
    
    assert len(chunks) == 4
    assert chunks[0].line_number == 1  # "First sentence on line 1"
    assert chunks[1].line_number == 1  # "Second sentence on line 1"
    assert chunks[2].line_number == 2  # "Third sentence on line 2"
    assert chunks[3].line_number == 2  # "Fourth sentence" starts on line 2


def test_split_into_sentences_across_paragraphs():
    """Test sentence splitting across multiple paragraphs."""
    text = """First paragraph sentence one. First paragraph sentence two.

Second paragraph sentence one. Second paragraph sentence two.

Third paragraph only sentence."""
    file_path = "test.txt"
    
    chunks = split_into_sentences(text, file_path)
    
    assert len(chunks) == 5
    assert chunks[0].line_number == 1  # "First paragraph sentence one"
    assert chunks[1].line_number == 1  # "First paragraph sentence two"
    assert chunks[2].line_number == 3  # "Second paragraph sentence one"
    assert chunks[3].line_number == 3  # "Second paragraph sentence two"
    assert chunks[4].line_number == 5  # "Third paragraph only sentence"


def test_split_into_sentences_with_newlines_in_sentence():
    """Test sentences that span multiple lines."""
    text = """This is a sentence that
spans across multiple
lines but is still one sentence. This is
another sentence spanning
two lines."""
    file_path = "test.txt"
    
    chunks = split_into_sentences(text, file_path)
    
    assert len(chunks) == 2
    # First sentence starts on line 1
    assert chunks[0].line_number == 1
    # Second sentence starts around line 3 (middle of first sentence)
    assert chunks[1].line_number == 3


def test_split_into_sentences_line_number_accuracy():
    """Test that sentence line numbers are calculated correctly."""
    text = """Line 1 sentence.
Line 2 sentence.
Line 3 sentence.

Line 5 after empty line sentence."""
    file_path = "test.txt"
    
    chunks = split_into_sentences(text, file_path)
    
    assert len(chunks) == 4
    assert chunks[0].line_number == 1  # "Line 1 sentence"
    assert chunks[1].line_number == 2  # "Line 2 sentence"
    assert chunks[2].line_number == 3  # "Line 3 sentence"
    assert chunks[3].line_number == 5  # "Line 5 after empty line sentence"
