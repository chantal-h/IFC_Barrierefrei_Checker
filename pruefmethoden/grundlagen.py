"""Gemeinsame numerische Prueffunktionen."""

# ==================================================
# IMPORTE
# ==================================================
import math
import operator

# Vergleichsoperatoren
VERGLEICHE = {
    ">=": operator.ge,
    "<=": operator.le,
    ">": operator.gt,
    "<": operator.lt,
    "==": operator.eq,
}


# ==================================================
# SOLL-IST-VERGLEICH
# ==================================================
def vergleich(ist_m, soll_m, op):

    # Kleine Toleranz gegen numerische
    # Rundungsfehler, nicht bauliche Toleranz
    if math.isclose(ist_m, soll_m, rel_tol=0, abs_tol=1e-9):
        return op in (">=", "<=", "==")
    return VERGLEICHE[op](ist_m, soll_m)
