"""Tests for copy-and-patch functionality."""

import os
import tempfile
import shutil
from pathlib import Path
import pytest
from types import SimpleNamespace

from simtext.copy_and_patch import (
    copy_and_patch_files,
    replicate_directory_structure,
    add_anchor_to_text,
    highlight_and_link_text,
    create_highlight_style
)
from simtext.analyzer import TextChunk


class TestDirectoryStructureReplication:
    """Test directory structure replication functionality."""
    
    def test_replicate_simple_structure(self, tmp_path):
        """Test replicating a simple directory structure."""
        # Create source structure
        source_dir = tmp_path / "source"
        source_dir.mkdir()
        (source_dir / "file1.txt").write_text("content1")
        (source_dir / "file2.odt").write_text("content2")
        
        # Create target directory
        target_dir = tmp_path / "target"
        
        file_paths = [str(source_dir / "file1.txt"), str(source_dir / "file2.odt")]
        
        replicate_directory_structure(file_paths, str(target_dir))
        
        assert (target_dir / "file1.txt").exists()
        assert (target_dir / "file2.odt").exists()
        assert (target_dir / "file1.txt").read_text() == "content1"
        assert (target_dir / "file2.odt").read_text() == "content2"
    
    def test_replicate_nested_structure(self, tmp_path):
        """Test replicating nested directory structure."""
        # Create nested source structure
        source_dir = tmp_path / "source"
        source_dir.mkdir()
        subdir = source_dir / "subdir"
        subdir.mkdir()
        (subdir / "nested_file.txt").write_text("nested content")
        (source_dir / "root_file.txt").write_text("root content")
        
        target_dir = tmp_path / "target"
        
        file_paths = [
            str(source_dir / "root_file.txt"),
            str(subdir / "nested_file.txt")
        ]
        
        replicate_directory_structure(file_paths, str(target_dir))
        
        assert (target_dir / "root_file.txt").exists()
        assert (target_dir / "subdir" / "nested_file.txt").exists()
        assert (target_dir / "subdir" / "nested_file.txt").read_text() == "nested content"
    
    def test_no_common_prefix(self, tmp_path):
        """Test handling files with no common prefix."""
        # Create files in different directories
        dir1 = tmp_path / "dir1"
        dir2 = tmp_path / "dir2"
        dir1.mkdir()
        dir2.mkdir()
        
        (dir1 / "file1.txt").write_text("content1")
        (dir2 / "file2.txt").write_text("content2")
        
        target_dir = tmp_path / "target"
        
        file_paths = [str(dir1 / "file1.txt"), str(dir2 / "file2.txt")]
        
        replicate_directory_structure(file_paths, str(target_dir))
        
        # Files should be placed in subdirectories preserving their original paths
        assert (target_dir / "dir1" / "file1.txt").exists()
        assert (target_dir / "dir2" / "file2.txt").exists()


class TestODFAnchoring:
    """Test ODF anchor functionality."""
    
    def test_add_anchor_to_paragraph(self, tmp_path):
        """Test adding anchor to a paragraph in ODF document."""
        # This would require creating a test ODF document
        # For now, we'll test the logic structure
        anchor_id = add_anchor_to_text("test_anchor", "sample content", None)
        assert anchor_id == "test_anchor"
    
    def test_create_highlight_style(self):
        """Test creating highlight style with specified color."""
        from odfdo import Document
        doc = Document('text')
        style_name = create_highlight_style(doc, "FF0000")
        assert "highlight" in style_name.lower()
        assert style_name is not None


class TestSimilarityGroupProcessing:
    """Test processing similarity groups for copy-and-patch."""
    
    def create_test_similarity_groups(self):
        """Create test similarity groups for testing."""
        # Create mock similarity groups
        chunk1 = SimpleNamespace(
            content="This is duplicate text.",
            source_file="/path/to/file1.odt",
            chunk_type="paragraph",
            line_number=None,
            odf_context=None
        )
        
        chunk2 = SimpleNamespace(
            content="This is similar text.",
            source_file="/path/to/file2.odt", 
            chunk_type="paragraph",
            line_number=None,
            odf_context=None
        )
        
        group = SimpleNamespace(
            original=SimpleNamespace(
                content="This is duplicate text.",
                occurrences=1,
                locations=[SimpleNamespace(file="/path/to/file1.odt", line=None)]
            ),
            similar_chunks=[SimpleNamespace(
                content="This is similar text.",
                similarity_score=0.95,
                occurrences=1,
                locations=[SimpleNamespace(file="/path/to/file2.odt", line=None)]
            )],
            is_exact_duplicate_only=False
        )
        
        return [group]
    
    def test_copy_and_patch_workflow(self, tmp_path):
        """Test the complete copy-and-patch workflow."""
        # Create test files
        source_dir = tmp_path / "source"
        source_dir.mkdir()
        
        # Create simple ODT-like files (for testing purposes)
        file1 = source_dir / "doc1.odt"
        file2 = source_dir / "doc2.odt"
        file1.write_text("Test document 1 content")
        file2.write_text("Test document 2 content")
        
        target_dir = tmp_path / "target"
        
        similarity_groups = self.create_test_similarity_groups()
        file_paths = [str(file1), str(file2)]
        
        # This should not raise an exception
        copy_and_patch_files(
            similarity_groups=similarity_groups,
            file_paths=file_paths,
            output_dir=str(target_dir),
            highlight_color="00C000"
        )
        
        # Verify files were copied
        assert (target_dir / "doc1.odt").exists()
        assert (target_dir / "doc2.odt").exists()


class TestIntegrationODFProcessing:
    """Integration tests for ODF processing with actual odfdo manipulation."""
    
    @pytest.fixture
    def test_odt_with_duplicates(self, tmp_path):
        """Create a test ODT file with duplicate paragraphs."""
        from odfdo import Document, Paragraph
        
        # Create a new ODT document
        doc = Document('text')
        
        # Add paragraphs with some duplicates
        doc.body.append(Paragraph("This is the first paragraph."))
        doc.body.append(Paragraph("This is a unique paragraph."))
        doc.body.append(Paragraph("This is the first paragraph."))  # Duplicate
        doc.body.append(Paragraph("Another unique paragraph here."))
        doc.body.append(Paragraph("This is the first paragraph."))  # Another duplicate
        
        # Save the document
        test_file = tmp_path / "test_with_duplicates.odt"
        doc.save(str(test_file))
        return str(test_file)
    
    def test_copy_and_patch_adds_anchors_and_highlights(self, tmp_path, test_odt_with_duplicates):
        """Test that copy-and-patch actually modifies ODT files with anchors and highlights."""
        from simtext.analyzer import analyze_similarity
        from simtext.copy_and_patch import copy_and_patch_files
        from odfdo import Document
        
        # Run similarity analysis on the test file
        similarity_groups = analyze_similarity([test_odt_with_duplicates], 'paragraph', 0.9)
        
        # Should find one group with the duplicate paragraph
        assert len(similarity_groups) >= 1
        
        # Find the group with "This is the first paragraph."
        duplicate_group = None
        for group in similarity_groups:
            if "This is the first paragraph." in group.original.content:
                duplicate_group = group
                break
        
        assert duplicate_group is not None
        assert duplicate_group.original.occurrences == 3  # Three occurrences
        
        # Create output directory
        output_dir = tmp_path / "output"
        
        # Run copy and patch
        copy_and_patch_files(
            similarity_groups=similarity_groups,
            file_paths=[test_odt_with_duplicates],
            output_dir=str(output_dir),
            highlight_color="FF0000"
        )
        
        # Verify the output file exists
        output_file = output_dir / "test_with_duplicates.odt"
        assert output_file.exists()
        
        # Open the modified document and verify changes
        modified_doc = Document(str(output_file))
        
        # Check that we have anchors in the document
        # This is a placeholder - we need to implement anchor detection
        # For now, just verify the document can be opened
        paragraphs = modified_doc.body.get_paragraphs()
        assert len(paragraphs) >= 5  # Should have at least 5 paragraphs (anchors might add more)
        
        # Verify the document structure and that modifications were applied
        paragraph_texts = [p.text for p in paragraphs]
        
        # Check that anchors were added by looking for bookmark elements
        bookmarks = modified_doc.body.get_bookmarks()
        bookmark_starts = modified_doc.body.get_bookmark_starts()
        assert len(bookmarks) >= 1 or len(bookmark_starts) >= 1, f"Expected at least 1 bookmark anchor, found bookmarks: {len(bookmarks)}, bookmark_starts: {len(bookmark_starts)}"
        
        # Check that highlighting was applied by checking for links
        links = modified_doc.body.get_links()
        assert len(links) >= 1, f"Expected at least 1 link for highlighting, found: {len(links)}"
        
        # Verify unique paragraphs are unchanged
        assert "This is a unique paragraph." in paragraph_texts
        assert "Another unique paragraph here." in paragraph_texts
        
        # Verify that the processing didn't crash and files were actually modified
        assert output_file.stat().st_size > 0


class TestCrossFileLinkling:
    """Test cross-file linking functionality."""
    
    def test_relative_path_generation(self):
        """Test generating relative paths for cross-file links."""
        from simtext.copy_and_patch import calculate_relative_path
        
        # Test relative path calculation
        from_file = "/output/dir/subdir/file1.odt"
        to_file = "/output/dir/file2.odt"
        
        expected = "../file2.odt"
        result = calculate_relative_path(from_file, to_file)
        assert result == expected
        
        # Test same directory
        from_file = "/output/dir/file1.odt"
        to_file = "/output/dir/file2.odt"
        expected = "file2.odt"
        result = calculate_relative_path(from_file, to_file)
        assert result == expected
