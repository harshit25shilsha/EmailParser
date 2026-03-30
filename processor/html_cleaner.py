# BeautifulSoup step
from bs4 import BeautifulSoup

def clean_email_body(raw_body):

    if "<html" in raw_body.lower() or "<div" in raw_body.lower() or "<p>" in raw_body.lower():

        soup = BeautifulSoup(raw_body, "lxml")

        for tag in soup(["script", "style"]):
            tag.decompose()

        clean_text = soup.get_text(separator=" ")

        clean_text = " ".join(clean_text.split())

        return clean_text

    else:
        return raw_body


def extract_tables_from_html(raw_body):

    soup = BeautifulSoup(raw_body, "lxml")

    tables_data = []

    for table in soup.find_all("table"):

        rows = []

        for row in table.find_all("tr"):

            cells = [cell.get_text(strip=True) for cell in row.find_all(["td", "th"])]

            if cells:
                rows.append(cells)

        if rows:
            tables_data.append(rows)

    return tables_data