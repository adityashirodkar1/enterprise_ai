import pandas as pd


class NexusWorksDataLoader:

    def __init__(self, excel_path):
        
        self.excel_path = excel_path

        self.tables = {
            "companies": pd.read_excel(excel_path, sheet_name="Companies"),
            "people": pd.read_excel(excel_path, sheet_name="People"),
            "products": pd.read_excel(excel_path, sheet_name="Products"),
            "markets": pd.read_excel(excel_path, sheet_name="Markets"),
            "strategies": pd.read_excel(excel_path, sheet_name="Strategies"),
            "events": pd.read_excel(excel_path, sheet_name="Events"),
            "financials": pd.read_excel(excel_path, sheet_name="Financials"),
            "opportunities": pd.read_excel(excel_path, sheet_name="Opportunities"),
            "customers": pd.read_excel(excel_path, sheet_name="Customers"),
            "projects": pd.read_excel(excel_path, sheet_name="Projects"),
            "decisions": pd.read_excel(excel_path, sheet_name="Decisions"),
            "risks": pd.read_excel(excel_path, sheet_name="Risks"),
            "competitors": pd.read_excel(excel_path, sheet_name="Competitors"),
            "documents": pd.read_excel(excel_path, sheet_name="Documents"),
            "document_entities": pd.read_excel(excel_path, sheet_name="Document_Entities"),
        }


    def get_table(self, table_name: str):

        if table_name not in self.tables:
            raise ValueError(f"Unkown table: {table_name}")
        
        return self.tables[table_name]
    

    def search_table(self, table_name: str, query: str):

        df = self.get_table(table_name)
        query = query.lower()
        mask = (df.astype(str).apply(
            lambda col: col.str.lower().str.contains(query, na=False)
        ).any(axis=1))

        return df[mask]


    def get_row_by_id(self, table_name: str, id_column: str, id_value):

        df = self.get_table(table_name)
        if id_column not in df.columns:
            raise ValueError(f"{table_name} has no column '{id_column}'")
        matches = df[df[id_column] == id_value]
        if matches.empty:
            return None
        return matches.iloc[0].to_dict()
