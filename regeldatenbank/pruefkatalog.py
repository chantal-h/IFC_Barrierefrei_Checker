
# ==========================================
# THEMatischer PRÜFKATALOG
# Hindernisfreies Bauen
# ==========================================

PRUEFKATALOG = {

    "Türen und Durchgänge": {

        "Gesamtbreite": {
            "ifc_klasse": "IfcDoor",
            "eigenschaft": "OverallWidth",
            "pruefmethode": "door_overall_width",
            "operator": "≥",
            "einheiten": ["m", "cm", "mm"],
            "verfuegbar": True
        },

        "Gesamthöhe": {
            "ifc_klasse": "IfcDoor",
            "eigenschaft": "OverallHeight",
            "pruefmethode": "ifc_attribute",
            "operator": "≥",
            "einheiten": ["m", "cm", "mm"],
            "verfuegbar": True
        },

        "Nutzbare Durchgangsbreite": {
            "verfuegbar": False
        },

        "Schwellenhöhe": {
            "verfuegbar": False
        },

        "Manövrierfläche": {
            "verfuegbar": False
        }
    },

    "Korridore und Verkehrsflächen": {

        "Nutzbare Korridorbreite": {
            "verfuegbar": False
        },

        "Nutzbare Korridorhöhe": {
            "verfuegbar": False
        },

        "Wendefläche": {
            "verfuegbar": False
        },

        "Engstellen": {
            "verfuegbar": False
        }
    },

    "Sanitärräume und Nasszellen": {

        "Nutzfläche des Raumes": {
            "ifc_klasse": "IfcSpace",
            "eigenschaft": "NetFloorArea",
            "pruefmethode": "sanitaer_nutzflaeche",
            "operator": "≥",
            "einheiten": ["m²"],
            "verfuegbar": True
        },

        "Minimale Raumabmessung": {
            "verfuegbar": False
        },

        "Zugangsbreite": {
            "verfuegbar": False
        },

        "Freie Bewegungsfläche": {
            "verfuegbar": False
        },

        "Freifläche vor dem WC": {
            "verfuegbar": False
        },

        "Seitliche Transferfläche": {
            "verfuegbar": False
        }
    },

    "Rampen": {

        "Längsgefälle": {
            "verfuegbar": False
        },

        "Nutzbare Rampenbreite": {
            "verfuegbar": False
        },

        "Podestabmessungen": {
            "verfuegbar": False
        }
    },

    "Aufzüge": {

        "Kabinenbreite": {
            "verfuegbar": False
        },

        "Kabinentiefe": {
            "verfuegbar": False
        },

        "Nutzbare Türbreite": {
            "verfuegbar": False
        },

        "Freifläche vor dem Aufzug": {
            "verfuegbar": False
        }
    },

    "Treppen": {

        "Stufenhöhe": {
            "verfuegbar": False
        },

        "Auftrittstiefe": {
            "verfuegbar": False
        },

        "Handlaufhöhe": {
            "verfuegbar": False
        }
    },

    "Bedienelemente": {

        "Bedienhöhe": {
            "verfuegbar": False
        },

        "Seitliche Erreichbarkeit": {
            "verfuegbar": False
        }
    },

    "Parkplätze": {

        "Parkplatzbreite": {
            "verfuegbar": False
        },

        "Parkplatzlänge": {
            "verfuegbar": False
        }
    },

    "Küchen": {

        "Freie Bewegungsfläche": {
            "verfuegbar": False
        },

        "Durchgangsbreite": {
            "verfuegbar": False
        }
    }
}


# ==========================================
# VERFÜGBARE PRÜFBEREICHE
# ==========================================

def pruefbereiche_laden():

    return list(PRUEFKATALOG.keys())


# ==========================================
# PRÜFKRITERIEN EINES BEREICHS
# ==========================================

def pruefkriterien_laden(bereich):

    return list(PRUEFKATALOG[bereich].keys())


# ==========================================
# DEFINITION EINES PRÜFKRITERIUMS
# ==========================================

def pruefdefinition_laden(bereich, kriterium):

    return PRUEFKATALOG[bereich][kriterium].copy()
