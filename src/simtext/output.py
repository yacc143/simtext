"""Output formatting functions."""

import click
from typing import List
from types import SimpleNamespace


def print_text_report(similarity_groups: List[SimpleNamespace], level: str, threshold: float):
    """Print similarity analysis results in text format to stdout."""
    
    if not similarity_groups:
        click.echo(f"No similar {level}s found with threshold {threshold}")
        return
    
    click.echo(f"\nFound {len(similarity_groups)} groups of similar {level}s:")
    
    for i, group in enumerate(similarity_groups, 1):
        click.echo(f"\n--- Group {i} ---")
        
        # Show the original content
        click.echo(f"ORIGINAL ({group.original.occurrences} occurrences):")
        for location in group.original.locations:
            if getattr(location, "line", None) is not None and location.line != 0:
                click.echo(f"  File: {location.file}:{location.line}")
            else:
                click.echo(f"  File: {location.file}")
        
        # Handle newlines in content with proper indentation
        formatted_content = group.original.content.replace('\n', '\n  ')
        click.echo(f"  Content: {formatted_content}")
        click.echo()
        
        # Show similar chunks or indicate exact duplicates only
        if group.similar_chunks:
            click.echo(f"  SIMILAR CHUNKS ({len(group.similar_chunks)} found):")
            for similar in group.similar_chunks:
                click.echo(f"  Similarity: {similar.similarity_score:.3f} ({similar.occurrences} occurrences)")
                for location in similar.locations:
                    if getattr(location, "line", None) is not None and location.line != 0:
                        click.echo(f"    File: {location.file}:{location.line}")
                    else:
                        click.echo(f"    File: {location.file}")
                # Handle newlines in content with proper indentation
                formatted_content = similar.content.replace('\n', '\n    ')
                click.echo(f"    Content: {formatted_content}")
                click.echo()
        else:
            click.echo(f"  SIMILAR CHUNKS: None (exact duplicates only)")
            click.echo()
