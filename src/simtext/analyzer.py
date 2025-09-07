"""Core similarity analysis functionality."""

import semhash
import re
from dataclasses import dataclass
from typing import List, Tuple
from types import SimpleNamespace


@dataclass
class TextChunk:
    content: str
    source_file: str
    chunk_type: str  # 'paragraph' or 'sentence'
    line_number: int  # actual line number in source file
    start_char: int


def split_into_paragraphs(text: str, file_path: str) -> List[TextChunk]:
    """Split text into paragraphs."""
    if not text.strip():
        return []
    
    # Split by double newlines to get paragraphs
    paragraphs = re.split(r'\n\s*\n', text)
    chunks = []
    
    # Track position in original text to find line numbers
    text_pos = 0
    
    for para in paragraphs:
        if para.strip():  # Skip empty paragraphs
            # Find where this paragraph starts in the original text
            para_start = text.find(para, text_pos)
            if para_start == -1:
                # Fallback: find stripped version
                para_start = text.find(para.strip(), text_pos)
            
            if para_start != -1:
                # Count newlines before this paragraph to get line number
                line_number = text[:para_start].count('\n') + 1
                
                chunks.append(TextChunk(
                    content=para.strip(),
                    source_file=file_path,
                    chunk_type='paragraph',
                    line_number=line_number,
                    start_char=para_start
                ))
                
                text_pos = para_start + len(para)
    
    return chunks


def split_into_sentences(text: str, file_path: str) -> List[TextChunk]:
    """Split text into sentences."""
    if not text.strip():
        return []
    
    chunks = []
    
    # Use a simpler approach: find sentence boundaries and extract text between them
    sentence_pattern = r'[.!?]+'
    
    # Find all sentence endings
    endings = []
    for match in re.finditer(sentence_pattern, text):
        endings.append(match.end())
    
    # Extract sentences
    start = 0
    for end in endings:
        # Find the actual end of the sentence (skip whitespace)
        sentence_end = end
        while sentence_end < len(text) and text[sentence_end].isspace():
            sentence_end += 1
            
        sentence_text = text[start:end].strip()
        
        # Reduced minimum length from 20 to 10 characters
        if sentence_text and len(sentence_text) > 10:  # Filter very short sentences
            # Count newlines before this sentence start to get line number
            line_number = text[:start].count('\n') + 1
            
            chunks.append(TextChunk(
                content=sentence_text,
                source_file=file_path,
                chunk_type='sentence',
                line_number=line_number,
                start_char=start
            ))
        
        start = sentence_end
    
    # Handle any remaining text after the last sentence
    if start < len(text):
        remaining_text = text[start:].strip()
        if remaining_text and len(remaining_text) > 10:  # Reduced from 20 to 10
            line_number = text[:start].count('\n') + 1
            chunks.append(TextChunk(
                content=remaining_text,
                source_file=file_path,
                chunk_type='sentence',
                line_number=line_number,
                start_char=start
            ))
    
    return chunks


def load_data(file_paths: List[str], chunk_level: str = 'paragraph') -> Tuple[List[str], List[TextChunk]]:
    """Load and chunk text data from given file paths."""
    all_chunks = []
    chunk_texts = []
    
    for path in file_paths:
        with open(path, 'r', encoding='utf-8') as file:
            text = file.read()
            
        if chunk_level == 'paragraph':
            chunks = split_into_paragraphs(text, path)
        elif chunk_level == 'sentence':
            chunks = split_into_sentences(text, path)
        else:
            # Default to file level
            chunks = [TextChunk(text, path, 'file', 1, 0)]
            
        all_chunks.extend(chunks)
        chunk_texts.extend([chunk.content for chunk in chunks])
    
    return chunk_texts, all_chunks


def analyze_similarity(file_paths: List[str], chunk_level: str = 'paragraph', threshold: float = 0.9) -> List[SimpleNamespace]:
    """Analyze text similarity and return results as namespace objects."""
    
    # Load and chunk the data
    chunk_texts, chunks_metadata = load_data(file_paths, chunk_level)
    
    if not chunk_texts:
        return []
    
    # Run similarity analysis
    sh = semhash.SemHash.from_records(records=chunk_texts)
    result = sh.self_deduplicate(threshold=threshold)
    
    if not result or not result.duplicates:
        return []
    
    # Create a mapping from content to list of chunks for quick lookup
    content_to_chunks = {}
    for chunk in chunks_metadata:
        if chunk.content not in content_to_chunks:
            content_to_chunks[chunk.content] = []
        content_to_chunks[chunk.content].append(chunk)
    
    # Convert results to namespace objects
    similarity_groups = []
    
    for duplicate_record in result.duplicates:
        original_content = duplicate_record.record
        original_chunks = content_to_chunks.get(original_content, [])
        
        # Filter out duplicates that match the original content exactly
        filtered_duplicates = [
            (content, score) for content, score in duplicate_record.duplicates 
            if content != original_content
        ]
        
        # Convert similar chunks to namespace objects
        similar_chunks = []
        for content, score in filtered_duplicates:
            chunks = content_to_chunks.get(content, [])
            locations = [
                SimpleNamespace(file=chunk.source_file, line=chunk.line_number)
                for chunk in chunks
            ]
            similar_chunks.append(SimpleNamespace(
                content=content,
                similarity_score=score,
                occurrences=len(chunks),
                locations=locations
            ))
        
        # Create original chunk info
        original_locations = [
            SimpleNamespace(file=chunk.source_file, line=chunk.line_number)
            for chunk in original_chunks
        ]
        
        # Create the similarity group
        group = SimpleNamespace(
            original=SimpleNamespace(
                content=original_content,
                occurrences=len(original_chunks),
                locations=original_locations
            ),
            similar_chunks=similar_chunks,
            is_exact_duplicate_only=(len(similar_chunks) == 0)
        )
        
        similarity_groups.append(group)
    
    return similarity_groups
