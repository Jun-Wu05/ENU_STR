"""CLI entry point for document parsing."""

import sys

from src.ingestion.document_models import UnsupportedFileTypeError
from src.ingestion.loader import load_document


def main() -> int:
    """Main entry point for the CLI.

    Returns:
        Exit code: 0 for success, 1 for error.
    """
    if len(sys.argv) != 2:
        print("Usage: python main.py <file_path>")
        return 1

    file_path = sys.argv[1]

    try:
        document = load_document(file_path)
    except UnsupportedFileTypeError as e:
        print(f"Error: {e}")
        return 1
    except RuntimeError as e:
        print(f"Error: {e}")
        return 1
    except FileNotFoundError:
        print(f"Error: File not found: {file_path}")
        return 1

    print(f"File: {document.file_path}")
    print(f"Type: {document.file_type}")
    print(f"Pages: {len(document.pages)}")
    print()

    for page in document.pages:
        print(f"--- Page {page.page_number} ---")
        print(page.text)
        print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
