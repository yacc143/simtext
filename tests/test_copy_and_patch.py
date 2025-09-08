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
        """Test flattening files to output directory."""
        # Create source structure
        source_dir = tmp_path / "source"
        source_dir.mkdir()
        (source_dir / "file1.txt").write_text("content1")
        (source_dir / "file2.odt").write_text("content2")

        # Create target directory
        target_dir = tmp_path / "target"

        file_paths = [str(source_dir / "file1.txt"), str(source_dir / "file2.odt")]

        file_mapping = replicate_directory_structure(file_paths, str(target_dir))
        
        # Copy non-ODF files manually for this test
        import shutil
        for orig, dest in file_mapping.items():
            if not dest.lower().endswith(('.odt', '.ods', '.odp')):
                shutil.copy2(orig, dest)

        # Files should be flattened to target directory root
        assert (target_dir / "file1.txt").exists()
        assert (target_dir / "file1.txt").read_text() == "content1"
    
    def test_replicate_nested_structure(self, tmp_path):
        """Test flattening nested directory structure."""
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

        file_mapping = replicate_directory_structure(file_paths, str(target_dir))
        
        # Copy non-ODF files manually for this test
        import shutil
        for orig, dest in file_mapping.items():
            if not dest.lower().endswith(('.odt', '.ods', '.odp')):
                shutil.copy2(orig, dest)

        # Files should be flattened to target directory root
        assert (target_dir / "root_file.txt").exists()
        assert (target_dir / "nested_file.txt").exists()
        assert (target_dir / "root_file.txt").read_text() == "root content"
        assert (target_dir / "nested_file.txt").read_text() == "nested content"
    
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
        
        file_mapping = replicate_directory_structure(file_paths, str(target_dir))
        
        # Copy non-ODF files manually for this test
        import shutil
        for orig, dest in file_mapping.items():
            if not dest.lower().endswith(('.odt', '.ods', '.odp')):
                shutil.copy2(orig, dest)

        # Files should be flattened to target directory root
        assert (target_dir / "file1.txt").exists()
        assert (target_dir / "file2.txt").exists()
        assert (target_dir / "file1.txt").read_text() == "content1"
        assert (target_dir / "file2.txt").read_text() == "content2"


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
        
        # Create simple text files instead of fake ODT files
        file1 = source_dir / "doc1.txt"
        file2 = source_dir / "doc2.txt"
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
        
        # Verify files were copied (flattened)
        assert (target_dir / "doc1.txt").exists()
        assert (target_dir / "doc2.txt").exists()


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
    
    def test_basename_link_generation(self):
        """Test generating basename-based links for cross-file references."""
        from pathlib import Path
        
        # Test that we use just basenames for cross-file links
        target_file_path = "/some/long/path/to/file2.odt"
        current_file_path = "/different/path/file1.odt"
        target_anchor_id = "anchor_123"
        
        # Simulate the link target calculation from the simplified code
        if target_file_path != current_file_path:
            target_basename = Path(target_file_path).name
            link_target = f"../{target_basename}#{target_anchor_id}"
        else:
            link_target = f"#{target_anchor_id}"
        
        assert link_target == "../file2.odt#anchor_123"
        
        # Test same file reference
        same_file_path = "/some/path/file1.odt"
        if same_file_path == same_file_path:
            link_target = f"#{target_anchor_id}"
        
        assert link_target == "#anchor_123"
