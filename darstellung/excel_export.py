# ==================================================
# IMPORTE
# ==================================================
import pandas as pd
from pathlib import Path


# Prüfergebnisse als Excel exportieren
def export_results(results, output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    results_table = pd.DataFrame(results)
    results_table.to_excel(output_path, index=False, sheet_name="Pruefergebnisse")
    print(f"\nErgebnisse gespeichert: {output_path}")
