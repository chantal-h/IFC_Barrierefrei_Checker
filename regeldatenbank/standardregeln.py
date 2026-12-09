# ==================================================
# IMPORTE
# ==================================================
import pandas as pd


# ==================================================
# STANDARDREGELN LADEN
# ==================================================
def load_rules(rules_path):
    rules = pd.read_excel(rules_path, sheet_name="Pruefregeln", header=3)
    return rules
