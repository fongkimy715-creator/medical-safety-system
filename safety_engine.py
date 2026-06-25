# safety_engine.py
import httpx

RXNAV_BASE_URL = "https://rxnav.nlm.nih.gov/REST"

# Secure database mapping official base ingredient RxCUIs to severe danger alerts
# "136411" = Sildenafil, "4917" = Nitroglycerin
# "1191" = Aspirin, "11289" = Warfarin
CORE_INTERACTION_RULES = {
    ("136411", "4917"): "CRITICAL: Severe hypotension and cardiovascular collapse risk.",
    ("1191", "11289"): "HIGH RISK: Potentiated antiplatelet effect, high risk of internal bleeding."
}

def get_rxcui(drug_name: str) -> str | None:
    """Converts a user-typed name into an official government RxNorm ID (RxCUI)"""
    url = f"{RXNAV_BASE_URL}/rxcui.json"
    params = {"name": drug_name.strip(), "search": 1}
    
    try:
        response = httpx.get(url, params=params)
        if response.status_code == 200:
            data = response.json()
            return data["idGroup"]["rxnormId"][0]
    except (KeyError, IndexError, httpx.RequestError):
        return None
    return None

def check_prescription(medications: list[str]):
    alerts = []
    rxcuis = {}
    
    # Step 1: Translate text names to official RxNorm IDs via NIH
    for med in medications:
        cui = get_rxcui(med)
        if cui:
            rxcuis[cui] = med
        else:
            alerts.append(f"System Warning: '{med}' could not be verified in RxNorm database.")

    # Step 2: Run the verified IDs through our clinical decision rules
    cui_keys = list(rxcuis.keys())
    for i in range(len(cui_keys)):
        for j in range(i + 1, len(cui_keys)):
            # Sort alphabetically so formatting matches our dictionary keys
            pair = tuple(sorted([cui_keys[i], cui_keys[j]]))
            
            if pair in CORE_INTERACTION_RULES:
                drug1 = rxcuis[pair[0]]
                drug2 = rxcuis[pair[1]]
                alerts.append(f"RxNorm Alert [{pair[0]} + {pair[1]}]: {drug1} + {drug2} -> {CORE_INTERACTION_RULES[pair]}")
                
    return alerts