# Import the module with custom settings
from bastionary import user_import_export

# Create a new instance with custom settings
user_import_export = user_import_export.UserImportExport(
    input_format="csv",
    output_format="json",
    import_path="/path/to/input.csv",
    export_path="/path/to/output.json"
)

# Export a dataframe from a pandas DataFrame
import pandas as pd
df = pd.DataFrame({"column1": [1, 2, 3], "column2": [4, 5, 6]})
user_import_export.export_from_dataframe(df, "df_export.json")

# Import a json file
user_import_export.import_from_file("df_export.json")
