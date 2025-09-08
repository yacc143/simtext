"""Copy and patch functionality for ODF documents."""

import os
import shutil
from pathlib import Path
from typing import List, Dict, Set, Optional, Tuple
from types import SimpleNamespace

from odfdo import Document, Paragraph, Span, Style, BookmarkStart, BookmarkEnd, Link


def find_common_prefix(file_paths: List[str]) -> str:
    """Find the common directory prefix of all file paths."""
    if not file_paths:
        return ""
    
    # Convert to Path objects
    paths = [Path(p) for p in file_paths]
    
    # Find common parts
    if len(paths) == 1:
        return str(paths[0].parent)
    
    # Get all parent parts for each path
    all_parts = [p.parts for p in paths]
    
    # Find common prefix
    common_parts = []
    if all_parts:
        min_length = min(len(parts) for parts in all_parts)
        for i in range(min_length):
            if all(parts[i] == all_parts[0][i] for parts in all_parts):
                common_parts.append(all_parts[0][i])
            else:
                break
    
    if common_parts:
        return str(Path(*common_parts))
    return ""


def replicate_directory_structure(file_paths: List[str], output_dir: str) -> Dict[str, str]:
    """
    Replicate directory structure in output directory.
    
    Returns:
        Dict mapping original file paths to new file paths
    """
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    common_prefix = find_common_prefix(file_paths)
    file_mapping = {}
    
    for file_path in file_paths:
        source = Path(file_path)
        
        # Calculate relative path from common prefix
        if common_prefix and source.is_relative_to(common_prefix):
            relative_path = source.relative_to(common_prefix)
        else:
            # If no common prefix, use the full path structure
            relative_path = source.relative_to(source.anchor) if source.is_absolute() else source
        
        target = output_path / relative_path
        
        # Create target directory if it doesn't exist
        target.parent.mkdir(parents=True, exist_ok=True)
        
        # Copy the file
        shutil.copy2(file_path, target)
        file_mapping[file_path] = str(target)
    
    return file_mapping


def calculate_relative_path(from_file: str, to_file: str) -> str:
    """Calculate relative path from one file to another."""
    from_path = Path(from_file)
    to_path = Path(to_file)
    
    try:
        # Get relative path from the directory containing from_file to to_file
        relative = to_path.relative_to(from_path.parent)
        return str(relative)
    except ValueError:
        # Files are not in a relative relationship, use relative_to from common ancestor
        try:
            # Find common ancestor and calculate relative path
            from_parent = from_path.parent
            relative_str = os.path.relpath(str(to_path), str(from_parent))
            return relative_str
        except ValueError:
            # Fallback to absolute path
            return str(to_path)


def create_highlight_style(document: Document, color: str, is_original: bool = False) -> str:
    """
    Create a highlight style with the specified color.
    
    Args:
        document: ODF Document object
        color: 6-digit hex color code (without #)
        is_original: If True, use foreground color; if False, use background color
    
    Returns:
        Style name for the created highlight style
    """
    style_type = "fg" if is_original else "bg"
    style_name = f"simtext_highlight_{style_type}_{color}"
    
    # Check if style already exists
    existing_styles = document.get_styles(family="text")
    for style in existing_styles:
        if style.name == style_name:
            return style_name
    
    # Create new text style
    from odfdo import Style
    
    if is_original:
        style = Style(
            family="text",
            name=style_name,
            color=f"#{color}"
        )
    else:
        style = Style(
            family="text",
            name=style_name,
            background_color=f"#{color}"
        )
    
    # Add style to document
    document.insert_style(style, automatic=True)
    
    return style_name


def add_anchor_to_text(anchor_id: str, text_content: str, odf_context) -> str:
    """
    Add an anchor to text in an ODF document using only odfdo API.
    
    Args:
        anchor_id: Unique ID for the anchor
        text_content: The text content to anchor
        odf_context: ODF context (paragraph or other element)
    
    Returns:
        The anchor ID that was created
    """
    if odf_context is None:
        print(f"DEBUG: add_anchor_to_text called with None odf_context for anchor {anchor_id}")
        return anchor_id
        
    try:
        # Store the original text
        original_text = odf_context.text or ""
        print(f"DEBUG: Adding anchor {anchor_id} to paragraph with text: '{original_text}'")
        
        # Create bookmark start and end elements
        bookmark_start = BookmarkStart(name=anchor_id)
        bookmark_end = BookmarkEnd(name=anchor_id)
        
        # Clear the paragraph and rebuild it with bookmarks
        odf_context.clear()
        
        # Set the text first
        odf_context.text = original_text
        
        # Add bookmark start at beginning
        odf_context.insert(bookmark_start, position=0)
        
        # Add bookmark end at the end
        odf_context.append(bookmark_end)
        
        print(f"DEBUG: Successfully added bookmark {anchor_id}, paragraph text is now: '{odf_context.text}'")
        
    except Exception as e:
        print(f"DEBUG ERROR: Could not add bookmark using odfdo API: {e}")
        import traceback
        traceback.print_exc()
        # Fallback to text marker
        current_text = odf_context.text or ""
        odf_context.text = f"[ANCHOR:{anchor_id}]{current_text}"
        print(f"DEBUG: Used fallback text marker, text is now: '{odf_context.text}'")
    
    return anchor_id
        
    # Use text marker approach since bookmark insertion creates empty paragraphs
    current_text = odf_context.text or ""
    # Prepend the anchor marker to the text
    odf_context.text = f"[ANCHOR:{anchor_id}]{current_text}"
    print(f"Added text anchor {anchor_id} to paragraph: '{current_text[:30]}...'")
    
    return anchor_id


def highlight_and_link_text(
    text_content: str,
    target_anchor_id: str,
    target_file_path: str,
    current_file_path: str,
    highlight_color: str,
    odf_context,
    document: Document,
    is_original: bool = False
) -> None:
    """
    Highlight text and add a link to the target anchor using improved matching.
    
    Args:
        text_content: Text to highlight and link
        target_anchor_id: ID of the target anchor
        target_file_path: Path to file containing the target anchor
        current_file_path: Path to current file
        highlight_color: 6-digit hex color for highlighting
        odf_context: ODF context element to modify
        document: ODF Document object for style creation
    """
    if odf_context is None:
        return
        
    # Calculate relative path if linking to different file
    if target_file_path != current_file_path:
        link_target = f"{calculate_relative_path(current_file_path, target_file_path)}#{target_anchor_id}"
    else:
        link_target = f"#{target_anchor_id}"
    
    try:
        # Create highlight style
        style_name = create_highlight_style(document, highlight_color, is_original)
        
        # Get current paragraph text
        current_text = odf_context.text or ""
        
        # Try exact substring matching only
        if text_content not in current_text:
            print(f"Warning: Text '{text_content}' not found in paragraph '{current_text}'")
            return
            
        # Find the position of the text to highlight
        start_pos = current_text.find(text_content)
        if start_pos == -1:
            return
            
        # Split the text around our target content
        before_text = current_text[:start_pos]
        after_text = current_text[start_pos + len(text_content):]
        
        # Clear the paragraph content
        odf_context.clear()
        odf_context.text = before_text
        
        # Create hyperlink with highlighted span using odfdo API
        hyperlink = Link(url=link_target)
        
        # Create span with highlighting style
        highlighted_span = Span(text_content, style=style_name)
        
        # Add the span to the hyperlink
        hyperlink.append(highlighted_span)
        
        # Add the hyperlink to the paragraph
        odf_context.append(hyperlink)
        
        # Add any remaining text after the hyperlink
        if after_text:
            # Use append_plain_text to add the remaining text
            odf_context.append_plain_text(after_text)
            
    except Exception as e:
        print(f"Warning: Could not create hyperlink using odfdo API: {e}")
        # Fallback to text marker
        current_text = odf_context.text or ""
        if text_content in current_text:
            odf_context.text = current_text.replace(text_content, f"[HIGHLIGHTED:{highlight_color}]{text_content}[LINK:{link_target}]")
        else:
            odf_context.text = f"{current_text}[HIGHLIGHTED:{highlight_color}]{text_content}[LINK:{link_target}]"


def update_odf_contexts_after_copy(
    similarity_groups: List[SimpleNamespace], 
    file_mapping: Dict[str, str]
) -> None:
    """
    Update ODF context references after files have been copied.
    The original ODF contexts point to the source files, but we need them to point 
    to the copied files.
    
    Strategy: Use paragraph content and position within the document to match 
    original paragraphs to their copied counterparts.
    """
    print("Updating ODF context references after file copy...")
    
    # Create a mapping from copied files to their documents and paragraphs
    copied_docs = {}
    copied_paragraphs = {}
    
    for original_file, copied_file in file_mapping.items():
        if copied_file.lower().endswith(('.odt', '.ods', '.odp')):
            try:
                doc = Document(copied_file)
                copied_docs[copied_file] = doc
                copied_paragraphs[copied_file] = doc.body.get_paragraphs()
            except Exception as e:
                print(f"Warning: Could not open {copied_file} as ODF document: {e}")
                # Skip files that aren't valid ODF documents
                continue
    
    # For each file, build a mapping from paragraph content to list of paragraph objects
    # in the order they appear in the document
    for original_file, copied_file in file_mapping.items():
        if copied_file.lower().endswith(('.odt', '.ods', '.odp')):
            copied_paras = copied_paragraphs.get(copied_file, [])
            
            # Build content-to-paragraphs mapping for the copied file
            content_to_paras = {}
            for para in copied_paras:
                content = para.text.strip()
                if content not in content_to_paras:
                    content_to_paras[content] = []
                content_to_paras[content].append(para)
            
            # Track which occurrence we're processing for each content
            content_usage_count = {}
            
            # Update all chunks that reference this file
            all_chunks = []
            
            # Collect all chunks from similarity groups for this file
            for group in similarity_groups:
                # Original locations
                for location in group.original.locations:
                    if (hasattr(location, 'chunk') and 
                        hasattr(location.chunk, 'source_file') and 
                        location.chunk.source_file == original_file):
                        all_chunks.append(location.chunk)
                
                # Similar chunk locations  
                for similar_chunk_group in group.similar_chunks:
                    for location in similar_chunk_group.locations:
                        if (hasattr(location, 'chunk') and 
                            hasattr(location.chunk, 'source_file') and 
                            location.chunk.source_file == original_file):
                            all_chunks.append(location.chunk)
            
            # Sort chunks by their original position in the document
            # We'll use the line number if available, or the order they appear in the groups
            chunks_with_position = []
            for i, chunk in enumerate(all_chunks):
                if hasattr(chunk, 'odf_context') and chunk.odf_context is not None:
                    # Try to find the position of this chunk's content in the original document
                    content = chunk.content.strip()
                    # Use the occurrence number within this content type
                    occurrence_num = content_usage_count.get(content, 0)
                    chunks_with_position.append((i, chunk, content, occurrence_num))
                    content_usage_count[content] = occurrence_num + 1
            
            # Now update each chunk to point to the correct copied paragraph
            for pos, chunk, content, occurrence_num in chunks_with_position:
                if content in content_to_paras and occurrence_num < len(content_to_paras[content]):
                    # Assign the nth occurrence of this content to the nth paragraph with this content
                    chunk.odf_context = content_to_paras[content][occurrence_num]
                    print(f"Updated ODF context for occurrence {occurrence_num + 1} of '{content[:30]}...'")
                else:
                    print(f"Warning: Could not find copied paragraph for occurrence {occurrence_num + 1} of '{content[:30]}...'")


def copy_and_patch_files(
    similarity_groups: List[SimpleNamespace],
    file_paths: List[str],
    output_dir: str,
    highlight_color: str
) -> None:
    """
    Main function to copy files and patch them with anchors and highlights.
    
    Args:
        similarity_groups: List of similarity groups from analyzer
        file_paths: List of input file paths
        output_dir: Output directory path
        highlight_color: 6-digit hex color for highlighting
    """
    print(f"DEBUG: copy_and_patch_files called with {len(similarity_groups)} groups, {len(file_paths)} files")
    
    # Step 1: Copy files and replicate directory structure
    file_mapping = replicate_directory_structure(file_paths, output_dir)
    print(f"DEBUG: File mapping: {file_mapping}")
    
    # Step 2: Update ODF context references to point to copied files
    update_odf_contexts_after_copy(similarity_groups, file_mapping)
    
    # Step 3: Open all ODF documents once and keep them loaded
    loaded_documents = {}
    for original_file, copied_file in file_mapping.items():
        if copied_file.lower().endswith(('.odt', '.ods', '.odp')):
            try:
                doc = Document(copied_file)
                loaded_documents[copied_file] = doc
                print(f"DEBUG: Loaded document {copied_file}")
            except Exception as e:
                print(f"DEBUG ERROR: Could not load {copied_file}: {e}")
    
    # Step 4: Process similarity groups with loaded documents
    anchor_counter = 0
    
    for group_idx, group in enumerate(similarity_groups):
        anchor_counter += 1
        anchor_id = f"simtext_anchor_{anchor_counter}"
        
        print(f"DEBUG: Processing group {group_idx + 1}/{len(similarity_groups)}, anchor_id={anchor_id}")
        print(f"DEBUG: Group original content: '{group.original.content}'")
        print(f"DEBUG: Group original occurrences: {group.original.occurrences}")
        print(f"DEBUG: Group has {len(group.similar_chunks)} similar chunks")
        
        # Find the canonical (first) occurrence
        canonical_location = group.original.locations[0]
        canonical_file = canonical_location.file
        canonical_new_file = file_mapping.get(canonical_file)
        canonical_chunk = getattr(canonical_location, 'chunk', None)
        
        print(f"DEBUG: Canonical file: {canonical_file} -> {canonical_new_file}")
        print(f"DEBUG: Canonical chunk exists: {canonical_chunk is not None}")
        
        if not canonical_new_file or canonical_new_file not in loaded_documents:
            print(f"DEBUG: Skipping group - no loaded document for {canonical_new_file}")
            continue
            
        # Get the loaded document
        doc = loaded_documents[canonical_new_file]
        
        # Add anchor to canonical location
        try:
            if (canonical_chunk and 
                hasattr(canonical_chunk, 'odf_context') and 
                canonical_chunk.odf_context is not None):
                print(f"DEBUG: Adding anchor directly to ODF context (no searching required)")
                
                # Create highlight style in document if it doesn't exist
                try:
                    style_name = create_highlight_style(doc, highlight_color)
                    print(f"DEBUG: Created highlight style: {style_name}")
                except Exception as style_error:
                    print(f"DEBUG: Could not create style: {style_error}")
                    pass
                
                # Add anchor directly to the stored ODF context
                add_anchor_to_text(anchor_id, group.original.content, canonical_chunk.odf_context)
                print(f"DEBUG: Added anchor {anchor_id} to canonical location")
                
            else:
                print(f"DEBUG ERROR: No ODF context available for canonical location - skipping anchor")
                continue
        except Exception as e:
            print(f"DEBUG ERROR: Could not add anchor: {e}")
            import traceback
            traceback.print_exc()
            continue
        
        # Process all similar chunks with the same loaded document
        all_similar_locations = []
        
        # Add other occurrences of the original text (excluding the first one)
        if group.original.occurrences > 1:
            all_similar_locations.extend(group.original.locations[1:])
            print(f"DEBUG: Added {len(group.original.locations[1:])} additional original occurrences")
        
        # Add similar (but not identical) chunks
        for similar_chunk in group.similar_chunks:
            all_similar_locations.extend(similar_chunk.locations)
            print(f"DEBUG: Added {len(similar_chunk.locations)} similar chunk locations")
        
        print(f"DEBUG: Total similar locations to process: {len(all_similar_locations)}")
        
        # Highlight and link all similar locations
        for loc_idx, location in enumerate(all_similar_locations):
            similar_file = location.file
            similar_new_file = file_mapping.get(similar_file)
            similar_chunk = getattr(location, 'chunk', None)
            
            print(f"DEBUG: Processing similar location {loc_idx + 1}/{len(all_similar_locations)}")
            print(f"DEBUG: Similar file: {similar_file} -> {similar_new_file}")
            
            if not similar_new_file or similar_new_file not in loaded_documents:
                print(f"DEBUG: Skipping location - no loaded document for {similar_new_file}")
                continue
            
            # Get the loaded document for this file
            similar_doc = loaded_documents[similar_new_file]
                
            try:
                # Find the appropriate content for this location
                content_to_highlight = group.original.content
                
                # If it's from similar_chunks, use that content instead
                for similar_chunk_group in group.similar_chunks:
                    if location in similar_chunk_group.locations:
                        content_to_highlight = similar_chunk_group.content
                        print(f"DEBUG: Using similar chunk content: '{content_to_highlight}'")
                        break
                
                # Check if we have direct ODF context
                if (similar_chunk and 
                    hasattr(similar_chunk, 'odf_context') and 
                    similar_chunk.odf_context is not None):
                    print(f"DEBUG: Using direct ODF context for highlighting")
                    
                    # Directly use the stored ODF context with the loaded document
                    highlight_and_link_text(
                        content_to_highlight,
                        anchor_id,
                        canonical_new_file,
                        similar_new_file,
                        highlight_color,
                        similar_chunk.odf_context,
                        similar_doc,  # Use the loaded document
                        is_original=False  # This is a copy/similar text
                    )
                    print(f"DEBUG: Added highlight to similar location {loc_idx + 1}")
                else:
                    print(f"DEBUG ERROR: No ODF context available for similar location - skipping highlight")
                    continue
                    
            except Exception as e:
                print(f"DEBUG ERROR: Could not highlight text: {e}")
                import traceback
                traceback.print_exc()
                continue
    
    # Step 5: Save all loaded documents once at the end
    print(f"DEBUG: Saving all loaded documents...")
    for file_path, doc in loaded_documents.items():
        try:
            # Debug: Check bookmarks before saving
            pre_save_bookmarks = doc.body.get_bookmarks()
            pre_save_bookmark_starts = doc.body.get_bookmark_starts()
            print(f"DEBUG: Before save {file_path} - bookmarks: {len(pre_save_bookmarks)}, bookmark_starts: {len(pre_save_bookmark_starts)}")
            
            # Debug: Check paragraphs
            paragraphs = doc.body.get_paragraphs()
            print(f"DEBUG: Document has {len(paragraphs)} paragraphs before save:")
            for i, para in enumerate(paragraphs):
                print(f"DEBUG:   Para {i}: '{para.text}'")
            
            # Debug: Check raw XML content with XPath
            xpath_starts = doc.body.get_elements('//text:bookmark-start')
            xpath_ends = doc.body.get_elements('//text:bookmark-end')
            print(f"DEBUG: XPath found {len(xpath_starts)} bookmark starts, {len(xpath_ends)} ends before save")
            
            doc.save(file_path)
            print(f"DEBUG: Saved {file_path}")
            
            # Immediate verification
            verify_doc = Document(file_path)
            verify_bookmarks = verify_doc.body.get_bookmarks()
            verify_bookmark_starts = verify_doc.body.get_bookmark_starts()
            verify_xpath_starts = verify_doc.body.get_elements('//text:bookmark-start')
            print(f"DEBUG: Verification for {file_path} - bookmarks: {len(verify_bookmarks)}, bookmark_starts: {len(verify_bookmark_starts)}, xpath_starts: {len(verify_xpath_starts)}")
            
        except Exception as e:
            print(f"DEBUG ERROR: Could not save {file_path}: {e}")
            import traceback
            traceback.print_exc()
    
    print(f"DEBUG: Copy and patch completed. Files saved to: {output_dir}")