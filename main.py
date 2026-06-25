# main.py
from fastapi import FastAPI
from pydantic import BaseModel, Field
from safety_engine import check_prescription

app = FastAPI(title="FHIR Clinical Decision Support Engine")

# --- FHIR COMPLIANT MODELS ---

class Coding(BaseModel):
    system: str = "http://www.nlm.nih.gov/research/mesh/rxnorm"
    code: str  # The RxCUI or drug name identifier
    display: str

class MedicationCodeableConcept(BaseModel):
    coding: list[Coding]

class Subject(BaseModel):
    reference: str  # e.g., "Patient/JACK-002"

class MedicationRequest(BaseModel):
    resourceType: str = "MedicationRequest"
    status: str = "active"
    intent: str = "order"
    subject: Subject
    medicationCodeableConcept: MedicationCodeableConcept

class FHIRPrescriptionBundle(BaseModel):
    resourceType: str = "Bundle"
    type: str = "collection"
    # A doctor can order multiple prescription resources at once
    entry: list[dict] 

@app.post("/fhir/verify")
async def verify_fhir_prescription(bundle: FHIRPrescriptionBundle):
    medications_to_check = []
    patient_id = "Unknown"
    
    # Loop through the FHIR bundle entries to extract our data
    for item in bundle.entry:
        resource = item.get("resource", {})
        if resource.get("resourceType") == "MedicationRequest":
            # Extract patient ID from subject reference (e.g. "Patient/JACK-002")
            patient_id = resource.get("subject", {}).get("reference", "Unknown").split("/")[-1]
            
            # Extract drug display name
            display_name = resource.get("medicationCodeableConcept", {}).get("coding", [{}])[0].get("display")
            if display_name:
                medications_to_check.append(display_name)
                
    # Run our RxNorm logic engine
    alerts = check_prescription(medications_to_check)
    
    if alerts:
        return {
            "resourceType": "OperationOutcome",
            "issue": [
                {
                    "severity": "error",
                    "code": "business-rule",
                    "diagnostics": alert,
                    "patient_id": patient_id
                } for alert in alerts
            ]
        }
        
    return {
        "resourceType": "OperationOutcome",
        "issue": [{"severity": "information", "code": "informational", "diagnostics": "No interaction risks found."}]
    }