from docx import Document

def read_word(file_path):

    text = ""

    try:
        doc = Document(file_path)

        for para_number, paragraph in enumerate(doc.paragraphs):

            if paragraph.text.strip():
                text += paragraph.text + "\n"

        for table_number, table in enumerate(doc.tables):

            text += f"\n--- Table {table_number + 1} ---\n"

            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells)
                if row_text.strip():
                    text += row_text + "\n"

        text = text.strip()

        return text

    except FileNotFoundError:
        print(f"Word file not found: {file_path}")
        return ""

    except Exception as e:
        print(f"Error reading Word file {file_path}: {e}")
        return ""