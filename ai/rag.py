
from pathlib import Path
from pypdf import PdfReader

# Determine the project directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Directory containing aviation reference documents
DOCUMENTS_DIR = PROJECT_ROOT / "documents"


def load_documents(directory=DOCUMENTS_DIR):
    """
    Load PDF documents and extract their text page by page.

    Returns:
        A list of dictionaries containing:
        - source: Original PDF filename
        - page: Page number
        - text: Extracted page text
    """

    documents = []

    directory = Path(directory)

    if not directory.exists():
        raise FileNotFoundError(
            f"Document directory not found: {directory}"
        )

    # Find every PDF in the directory and its subdirectories
    pdf_files = sorted(directory.rglob("*.pdf"))

    for pdf_file in pdf_files:
        print(f"Loading: {pdf_file.name}")

        try:
            reader = PdfReader(str(pdf_file))

            # Extract text from each page
            for page_number, page in enumerate(reader.pages, start=1):

                text = page.extract_text()

                # Skip pages without extractable text
                if not text or not text.strip():
                    continue

                documents.append({
                    "source": str(pdf_file.relative_to(directory)),
                    "page": page_number,
                    "text": text.strip()
                })

        except Exception as error:
            print(f"Could not read {pdf_file.name}: {error}")

    return documents
