import openpyxl
import pandas as pd

def read_excel(file_path):

    text = ""

    try:
        workbook = openpyxl.load_workbook(file_path)

        sheet_names = workbook.sheetnames

        print(f"Found {len(sheet_names)} sheet(s) in {file_path}")

        for sheet_name in sheet_names:

            text += f"\n--- Sheet: {sheet_name} ---\n"

            df = pd.read_excel(file_path, sheet_name=sheet_name)

            df = df.dropna(how="all")

            df = df.dropna(axis=1, how="all")

            text += df.to_string(index=False)
            text += "\n"

        text = text.strip()

        return text

    except FileNotFoundError:
        print(f"Excel file not found: {file_path}")
        return ""

    except Exception as e:
        print(f"Error reading Excel file {file_path}: {e}")
        return ""


def get_excel_summary(file_path):

    summary = {}

    try:
        workbook = openpyxl.load_workbook(file_path)

        summary["total_sheets"] = len(workbook.sheetnames)
        summary["sheet_names"] = workbook.sheetnames
        summary["sheets_detail"] = []

        for sheet_name in workbook.sheetnames:

            sheet = workbook[sheet_name]

            sheet_info = {
                "name": sheet_name,
                "total_rows": sheet.max_row,
                "total_columns": sheet.max_column
            }

            summary["sheets_detail"].append(sheet_info)

        return summary

    except Exception as e:
        print(f"Error getting Excel summary: {e}")
        return {}