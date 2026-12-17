"""Generate the synthetic discharge notes in data/notes/.

Every note is fictional. Patients are identified only by a synthetic ID
(SYN-001 ... SYN-020); there are no names, dates of birth or record numbers.
The clinical content is illustrative and must not be used as medical guidance.

Run: python scripts/make_notes.py
"""
from pathlib import Path

NOTES = [
    dict(id="SYN-001", age=67, sex="male", dx="Acute decompensated heart failure",
         course="Admitted with shortness of breath and leg swelling. Treated with intravenous diuretics and lost 4 kg of fluid over 5 days. Echocardiogram showed an ejection fraction of 35 percent.",
         meds=["Furosemide 40 mg by mouth once daily", "Lisinopril 10 mg by mouth once daily", "Metoprolol succinate 50 mg by mouth once daily"],
         follow="Cardiology clinic in 7 days. Basic metabolic panel in 1 week.",
         instr="Weigh yourself every morning. Limit salt to 2 grams per day. Call the clinic if weight rises by more than 2 kg in 3 days."),
    dict(id="SYN-002", age=54, sex="female", dx="Community-acquired pneumonia",
         course="Admitted with fever, cough and low oxygen levels. Chest X-ray showed right lower lobe consolidation. Improved on antibiotics and was off oxygen by day 3.",
         meds=["Amoxicillin-clavulanate 875 mg by mouth twice daily for 5 more days", "Paracetamol 500 mg by mouth every 6 hours as needed for fever"],
         follow="Primary care visit in 10 days. Repeat chest X-ray in 6 weeks.",
         instr="Finish the full antibiotic course. Return if breathing gets worse or fever returns."),
    dict(id="SYN-003", age=71, sex="male", dx="COPD exacerbation",
         course="Admitted with worsening breathlessness and wheeze after a viral infection. Treated with nebulised bronchodilators and oral steroids. Oxygen saturation stable at 92 percent on room air at discharge.",
         meds=["Prednisolone 40 mg by mouth once daily for 3 more days", "Tiotropium inhaler 18 mcg once daily", "Salbutamol inhaler 2 puffs every 4 hours as needed"],
         follow="Pulmonary rehabilitation referral sent. Respiratory clinic in 4 weeks.",
         instr="Check inhaler technique with the pharmacist. Stop smoking; a cessation referral was made."),
    dict(id="SYN-004", age=29, sex="female", dx="Diabetic ketoacidosis in type 1 diabetes",
         course="Admitted with vomiting and high blood glucose after missed insulin doses. Treated with an insulin infusion and intravenous fluids. Ketones cleared within 24 hours.",
         meds=["Insulin glargine 22 units subcutaneously at bedtime", "Insulin aspart per carbohydrate ratio of 1 unit per 10 grams with meals"],
         follow="Diabetes educator visit in 3 days. Endocrinology clinic in 2 weeks.",
         instr="Check blood glucose before meals and at bedtime. Follow the sick-day rules leaflet and never stop basal insulin."),
    dict(id="SYN-005", age=46, sex="male", dx="Cellulitis of the left lower leg",
         course="Admitted with a red, warm and swollen left shin. Treated with intravenous antibiotics for 2 days, then switched to oral antibiotics as redness receded.",
         meds=["Cefalexin 500 mg by mouth four times daily for 5 more days"],
         follow="Wound check with the practice nurse in 3 days.",
         instr="Keep the leg raised when sitting. Return if redness spreads beyond the marked line."),
    dict(id="SYN-006", age=38, sex="female", dx="Acute pyelonephritis",
         course="Admitted with flank pain, fever and painful urination. Urine culture grew E. coli sensitive to ciprofloxacin. Fever settled after 48 hours.",
         meds=["Ciprofloxacin 500 mg by mouth twice daily for 7 more days"],
         follow="Primary care visit in 1 week with repeat urine test.",
         instr="Drink plenty of fluids. Return if vomiting prevents taking tablets."),
    dict(id="SYN-007", age=82, sex="female", dx="Left hip fracture treated with hemiarthroplasty",
         course="Admitted after a fall at home. Underwent left hip hemiarthroplasty on day 2. Mobilising with a walking frame with physiotherapy support by day 5.",
         meds=["Enoxaparin 40 mg subcutaneously once daily for 28 days", "Paracetamol 1 g by mouth every 6 hours", "Calcium and vitamin D tablet once daily"],
         follow="Orthopaedic clinic in 6 weeks. Falls clinic referral sent.",
         instr="Follow hip precautions given by physiotherapy. Use the walking frame at all times."),
    dict(id="SYN-008", age=74, sex="male", dx="Atrial fibrillation with rapid ventricular response",
         course="Admitted with palpitations and a heart rate of 150. Rate controlled with beta blockers. Started on anticoagulation after stroke risk assessment.",
         meds=["Bisoprolol 5 mg by mouth once daily", "Apixaban 5 mg by mouth twice daily"],
         follow="Cardiology clinic in 4 weeks. Kidney function test in 2 weeks.",
         instr="Report any unusual bleeding or black stools. Do not miss apixaban doses."),
    dict(id="SYN-009", age=61, sex="male", dx="Non-ST-elevation myocardial infarction",
         course="Admitted with chest pain and a raised troponin. Coronary angiogram showed a blocked right coronary artery, treated with one drug-eluting stent.",
         meds=["Aspirin 75 mg by mouth once daily", "Ticagrelor 90 mg by mouth twice daily for 12 months", "Atorvastatin 80 mg by mouth at night", "Ramipril 2.5 mg by mouth once daily"],
         follow="Cardiac rehabilitation in 2 weeks. Cardiology clinic in 6 weeks.",
         instr="Do not stop ticagrelor without speaking to cardiology. Call emergency services for chest pain lasting more than 10 minutes."),
    dict(id="SYN-010", age=57, sex="female", dx="Upper gastrointestinal bleed from a duodenal ulcer",
         course="Admitted with black stools and dizziness. Haemoglobin fell to 78 g/L and 2 units of blood were given. Endoscopy treated a bleeding duodenal ulcer. Helicobacter pylori test was positive.",
         meds=["Omeprazole 40 mg by mouth twice daily for 8 weeks", "Helicobacter pylori eradication therapy for 14 days"],
         follow="Repeat blood count in 1 week. Gastroenterology clinic in 8 weeks.",
         instr="Avoid anti-inflammatory painkillers such as ibuprofen. Return for further black stools or vomiting blood."),
    dict(id="SYN-011", age=24, sex="male", dx="Acute asthma attack",
         course="Admitted with severe wheeze after exposure to cat dander. Treated with nebulisers and oral steroids. Peak flow improved from 45 to 85 percent of predicted.",
         meds=["Prednisolone 40 mg by mouth once daily for 4 more days", "Budesonide-formoterol inhaler 2 puffs twice daily"],
         follow="Asthma nurse review in 2 weeks.",
         instr="Use a written asthma action plan. Avoid known triggers such as cats."),
    dict(id="SYN-012", age=19, sex="female", dx="Acute appendicitis treated with laparoscopic appendectomy",
         course="Admitted with right lower abdominal pain. Ultrasound confirmed appendicitis. Underwent laparoscopic appendectomy without complications and was eating normally by day 2.",
         meds=["Paracetamol 1 g by mouth every 6 hours as needed", "Ibuprofen 400 mg by mouth every 8 hours with food as needed"],
         follow="Surgical wound check in 10 days.",
         instr="No heavy lifting for 2 weeks. Return for fever or redness around the wounds."),
    dict(id="SYN-013", age=69, sex="male", dx="Ischaemic stroke affecting the right arm",
         course="Admitted with sudden right arm weakness. MRI confirmed a small left-sided ischaemic stroke. Weakness improved with therapy; swallowing assessment was normal.",
         meds=["Clopidogrel 75 mg by mouth once daily", "Atorvastatin 80 mg by mouth at night"],
         follow="Stroke clinic in 4 weeks. Community occupational therapy referral sent.",
         instr="Do not drive for at least 1 month. Call emergency services for new weakness or speech problems."),
    dict(id="SYN-014", age=63, sex="female", dx="Sepsis from a urinary source",
         course="Admitted with fever, confusion and low blood pressure. Blood cultures grew Klebsiella. Treated with intravenous antibiotics and fluids; confusion resolved by day 3.",
         meds=["Co-amoxiclav 625 mg by mouth three times daily for 5 more days"],
         follow="Primary care visit in 1 week with repeat blood tests.",
         instr="Return if confusion, fever or dizziness come back."),
    dict(id="SYN-015", age=42, sex="male", dx="Left kidney stone",
         course="Admitted with severe left flank pain. CT showed a 5 mm stone in the left ureter. Pain controlled and the stone passed on day 2.",
         meds=["Diclofenac 50 mg by mouth three times daily as needed for 5 days"],
         follow="Urology clinic in 6 weeks with stone analysis results.",
         instr="Drink at least 2.5 litres of fluid a day. Strain urine and keep any further stones."),
    dict(id="SYN-016", age=50, sex="male", dx="Acute pancreatitis due to gallstones",
         course="Admitted with severe upper abdominal pain and a raised lipase. Managed with fluids, pain relief and bowel rest. Ultrasound showed gallstones.",
         meds=["Paracetamol 1 g by mouth every 6 hours as needed"],
         follow="Surgical review for gallbladder removal within 2 weeks.",
         instr="Eat a low-fat diet until surgery. Avoid alcohol."),
    dict(id="SYN-017", age=35, sex="female", dx="Deep vein thrombosis of the right leg",
         course="Admitted with a swollen, painful right calf. Ultrasound confirmed a thrombosis in the popliteal vein. Started on anticoagulation.",
         meds=["Rivaroxaban 15 mg by mouth twice daily for 21 days, then 20 mg once daily"],
         follow="Anticoagulation clinic in 3 weeks. Plan for at least 3 months of treatment.",
         instr="Report any unusual bleeding. Keep active and avoid long periods of sitting."),
    dict(id="SYN-018", age=78, sex="female", dx="Hypoglycaemia in type 2 diabetes",
         course="Admitted after being found drowsy with a blood glucose of 2.1 mmol/L. Recent kidney function decline had increased sulfonylurea effect. Gliclazide was stopped.",
         meds=["Metformin 500 mg by mouth twice daily", "Gliclazide stopped"],
         follow="Diabetes clinic in 2 weeks. Kidney function test in 1 week.",
         instr="Check blood glucose twice daily. Keep a fast-acting sugar source at home."),
    dict(id="SYN-019", age=48, sex="male", dx="Pulmonary embolism",
         course="Admitted with sudden breathlessness and chest pain after a long flight. CT pulmonary angiogram confirmed bilateral pulmonary emboli. Remained stable without oxygen by day 2.",
         meds=["Apixaban 10 mg by mouth twice daily for 7 days, then 5 mg twice daily"],
         follow="Anticoagulation clinic in 2 weeks. Respiratory clinic in 3 months.",
         instr="Return for worsening breathlessness, fainting or coughing blood."),
    dict(id="SYN-020", age=33, sex="female", dx="Migraine with prolonged aura",
         course="Admitted with visual disturbance and a severe headache. CT and MRI of the brain were normal. Symptoms resolved within 24 hours.",
         meds=["Sumatriptan 50 mg by mouth at headache onset, maximum 2 doses per day", "Propranolol 40 mg by mouth twice daily for prevention"],
         follow="Neurology clinic in 8 weeks. Keep a headache diary.",
         instr="Avoid known triggers such as missed meals. Seek urgent care for a sudden severe headache or new weakness."),
]

TEMPLATE = """# Discharge summary {id}

Synthetic record. Fictional patient. Not real medical data.

## Patient
Patient {id} is a {age}-year-old {sex}.

## Diagnosis
{dx}.

## Hospital course
{course}

## Discharge medications
{meds}

## Follow-up
{follow}

## Instructions
{instr}
"""


def main() -> None:
    out = Path(__file__).resolve().parent.parent / "data" / "notes"
    out.mkdir(parents=True, exist_ok=True)
    for n in NOTES:
        text = TEMPLATE.format(**{**n, "meds": "\n".join(f"- {m}." for m in n["meds"])})
        (out / f"{n['id']}.md").write_text(text, encoding="utf-8")
    print(f"wrote {len(NOTES)} notes to {out}")


if __name__ == "__main__":
    main()
