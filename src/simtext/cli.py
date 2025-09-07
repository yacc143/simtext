"""Command line interface for simtext."""

import click
import semhash

def load_data(file_paths : list[str]) -> list[str]:
    """Load text data from given file paths."""
    texts = []
    for path in file_paths:
        with open(path, 'r', encoding='utf-8') as file:
            texts.append(file.read())
    return texts

@click.command()
@click.argument("input", nargs=-1, type=click.Path(exists=True))
def main(input):
    """SIMiliar TEXT analyser CLI."""
    global sh, result, texts

    click.echo(f"Hello World {input!r}")
    texts = load_data(list(input))
    sh = semhash.SemHash.from_records(records=texts)
    result = sh.self_deduplicate(threshold=0.9)
    import pprint
    pprint.pprint(result)


if __name__ == "__main__":
    main()
