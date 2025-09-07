"""Unit tests for ODF document processing."""

import pytest
import tempfile
import os
from pathlib import Path
from odfdo import Document, Paragraph
from src.simtext.analyzer import extract_odf_paragraphs, extract_odf_sentences, load_data


class TestODFProcessing:
    """Test ODF document processing functionality."""
    
    def create_test_odt(self, paragraphs_text: list) -> str:
        """Create a temporary ODF document with given paragraph texts."""
        # Create a new document
        doc = Document('text')
        
        print(f"DEBUG: Creating ODT with paragraphs: {paragraphs_text}")
        
        # Add paragraphs using the correct odfdo pattern
        for text in paragraphs_text:
            if text.strip():  # Only add non-empty paragraphs
                # Use the constructor approach from odfdo homepage
                para = Paragraph(text)
                print(f"DEBUG: Created paragraph with constructor: {repr(para)}")
                print(f"DEBUG: Paragraph text: {repr(getattr(para, 'text', 'NO_TEXT'))}")
                doc.body.append(para)
        
        # Save to temporary file
        temp_file = tempfile.NamedTemporaryFile(suffix='.odt', delete=False)
        temp_file.close()
        doc.save(temp_file.name)
        
        print(f"DEBUG: Saved ODT file to: {temp_file.name}")
        
        # Try to read it back and see what we get
        test_doc = Document(temp_file.name)
        test_paragraphs = test_doc.body.get_paragraphs()
        print(f"DEBUG: Read back {len(test_paragraphs)} paragraphs from saved file")
        for i, para in enumerate(test_paragraphs):
            print(f"DEBUG: Paragraph {i} text: {repr(getattr(para, 'text', 'NO_TEXT'))}")
        
        return temp_file.name
    
    def test_extract_odf_paragraphs(self):
        """Test extracting paragraphs from ODF document."""
        # Create test document
        test_paragraphs = [
            "First paragraph content.",
            "Second paragraph content.", 
            "",  # Empty paragraph
            "Third paragraph content."
        ]
        odt_file = self.create_test_odt(test_paragraphs)
        
        try:
            # Test the function
            print(f"DEBUG: Calling extract_odf_paragraphs on {odt_file}")
            chunks = extract_odf_paragraphs(odt_file)
            print(f"DEBUG: Got {len(chunks)} chunks")
            for i, chunk in enumerate(chunks):
                print(f"DEBUG: Chunk {i}: {repr(chunk.content)}")
            
            # Should filter out empty paragraphs
            assert len(chunks) == 3
            assert chunks[0].content == "First paragraph content."
            assert chunks[0].source_file == odt_file
            assert chunks[0].chunk_type == "paragraph"
            assert chunks[0].line_number is None
            assert chunks[0].odf_context is not None  # Should have ODF paragraph object
            
            assert chunks[1].content == "Second paragraph content."
            assert chunks[2].content == "Third paragraph content."
            
        finally:
            # Clean up
            os.unlink(odt_file)
    
    def test_extract_odf_sentences(self):
        """Test extracting sentences from ODF document."""
        # Create test document with sentences
        test_paragraphs = [
            "First sentence. Second sentence! Third sentence?"
        ]
        odt_file = self.create_test_odt(test_paragraphs)
        
        try:
            # Test the function
            print(f"DEBUG: Calling extract_odf_sentences on {odt_file}")
            chunks = extract_odf_sentences(odt_file)
            print(f"DEBUG: Got {len(chunks)} sentence chunks")
            for i, chunk in enumerate(chunks):
                print(f"DEBUG: Sentence chunk {i}: {repr(chunk.content)}")
            
            assert len(chunks) == 3
            assert chunks[0].content == "First sentence."
            assert chunks[0].source_file == odt_file
            assert chunks[0].chunk_type == "sentence"
            assert chunks[0].line_number is None
            assert chunks[0].odf_context is not None  # Should reference the paragraph
            
            assert chunks[1].content == "Second sentence!"
            assert chunks[2].content == "Third sentence?"
            
        finally:
            # Clean up
            os.unlink(odt_file)
    
    def test_extract_odf_sentences_multiple_paragraphs(self):
        """Test extracting sentences from multiple paragraphs."""
        test_paragraphs = [
            "Para 1 sentence 1. Para 1 sentence 2.",
            "Para 2 sentence 1. Para 2 sentence 2."
        ]
        odt_file = self.create_test_odt(test_paragraphs)
        
        try:
            chunks = extract_odf_sentences(odt_file)
            
            assert len(chunks) == 4
            assert chunks[0].content == "Para 1 sentence 1."
            assert chunks[1].content == "Para 1 sentence 2."
            assert chunks[2].content == "Para 2 sentence 1."
            assert chunks[3].content == "Para 2 sentence 2."
            
        finally:
            os.unlink(odt_file)
    
    def test_load_data_with_odf_files(self):
        """Test load_data function with ODF files."""
        test_paragraphs = ["ODF paragraph content."]
        odt_file = self.create_test_odt(test_paragraphs)
        
        try:
            # Test with .odt file
            chunk_texts, chunks_metadata = load_data([odt_file], "paragraph")
            
            assert len(chunk_texts) == 1
            assert chunk_texts[0] == "ODF paragraph content."
            assert len(chunks_metadata) == 1
            assert chunks_metadata[0].source_file == odt_file
            assert chunks_metadata[0].odf_context is not None
            
        finally:
            os.unlink(odt_file)
    
    def test_load_data_mixed_file_types(self):
        """Test load_data with mixed file types."""
        # Create temporary text file
        text_file = tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False)
        text_file.write("Text file content.")
        text_file.close()
        
        # Create ODF file
        test_paragraphs = ["ODF paragraph content."]
        odt_file = self.create_test_odt(test_paragraphs)
        
        try:
            # Test with mixed file types
            chunk_texts, chunks_metadata = load_data([text_file.name, odt_file], "paragraph")
            
            assert len(chunk_texts) == 2
            assert len(chunks_metadata) == 2
            
            # Check that we have both file types
            file_types = {chunk.source_file for chunk in chunks_metadata}
            assert text_file.name in file_types
            assert odt_file in file_types
            
            # Check that text file has line numbers, ODF doesn't
            text_chunk = next(chunk for chunk in chunks_metadata if chunk.source_file == text_file.name)
            odf_chunk = next(chunk for chunk in chunks_metadata if chunk.source_file == odt_file)
            
            assert text_chunk.line_number is not None
            assert odf_chunk.line_number is None
            assert odf_chunk.odf_context is not None
            
        finally:
            # Clean up
            os.unlink(text_file.name)
            os.unlink(odt_file)
    
    def test_odf_sentence_filtering(self):
        """Test that very short sentences are filtered out in ODF documents."""
        test_paragraphs = [
            "This is a long enough sentence. No. This is also long enough!"
        ]
        odt_file = self.create_test_odt(test_paragraphs)
        
        try:
            chunks = extract_odf_sentences(odt_file)
            
            # Should only get the long sentences, "No." should be filtered out
            assert len(chunks) == 2
            assert "This is a long enough sentence" in chunks[0].content
            assert "This is also long enough" in chunks[1].content
            
        finally:
            os.unlink(odt_file)
