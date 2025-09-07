"""Command line interface for simtext."""

import click
from .analyzer import analyze_similarity
from .output import print_text_report


@click.command()
@click.argument("input", nargs=-1, type=click.Path(exists=True))
@click.option("--level", type=click.Choice(['file', 'paragraph', 'sentence']), 
              default='paragraph', help="Level of text chunking for comparison")
@click.option("--threshold", type=float, default=0.9, 
              help="Similarity threshold (0.0-1.0)")
def main(input, level, threshold):
    """SIMiliar TEXT analyser CLI."""
    
    if not input:
        click.echo("No input files provided.")
        return
    
    click.echo(f"Analyzing {len(input)} files at {level} level...")
    
    # Run the analysis
    similarity_groups = analyze_similarity(list(input), level, threshold)
    
    # Output the results
    print_text_report(similarity_groups, level, threshold)


if __name__ == "__main__":
    main()
