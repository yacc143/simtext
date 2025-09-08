"""Command line interface for simtext."""

import click
import os
from .analyzer import analyze_similarity
from .output import print_text_report


@click.command()
@click.argument("input", nargs=-1, type=click.Path(exists=True))
@click.option("--level", type=click.Choice(['file', 'paragraph', 'sentence']), 
              default='paragraph', help="Level of text chunking for comparison")
@click.option("--threshold", type=float, default=0.9, 
              help="Similarity threshold (0.0-1.0)")
@click.option("--outputdir", type=click.Path(), default=None,
              help="Output directory for copy and patch mode")
@click.option("--colour", type=str, default="00C000",
              help="6 digit hex RGB color value (e.g., FF0000)")
def main(input, level, threshold, outputdir, colour):
    """SIMiliar TEXT analyser CLI."""
    
    if not input:
        click.echo("No input files provided.")
        return
    
    # Validate colour option
    if not (len(colour) == 6 and all(c in '0123456789ABCDEFabcdef' for c in colour)):
        click.echo("Error: --colour must be a 6 digit hex RGB value (e.g., FF0000)")
        return
    
    # Determine output mode based on outputdir
    output_mode = 'copy-and-patch' if outputdir is not None else 'report'
    
    # Handle output directory for copy-and-patch mode
    if output_mode == 'copy-and-patch':
        if not os.path.exists(outputdir):
            os.makedirs(outputdir)
            click.echo(f"Created output directory: {outputdir}")
    
    click.echo(f"Analyzing {len(input)} files at {level} level...")
    
    # Run the analysis
    similarity_groups = analyze_similarity(list(input), level, threshold)
    
    # Output the results based on mode
    if output_mode == 'report':
        print_text_report(similarity_groups, level, threshold)
    elif output_mode == 'copy-and-patch':
        from .copy_and_patch import copy_and_patch_files
        copy_and_patch_files(similarity_groups, list(input), outputdir, colour)


if __name__ == "__main__":
    main()
