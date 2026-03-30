import fitz  

def read_pdf(file_path):

    text = ""

    try:
        doc = fitz.open(file_path)

        for page_number in range(len(doc)):

            page = doc[page_number]

            page_text = page.get_text()

            text += f"\n--- Page {page_number + 1} ---\n"
            text += page_text

        doc.close()

        text = text.strip()

        return text

    except FileNotFoundError:
        print(f"PDF file not found: {file_path}")
        return ""

    except Exception as e:
        print(f"Error reading PDF {file_path}: {e}")
        return ""