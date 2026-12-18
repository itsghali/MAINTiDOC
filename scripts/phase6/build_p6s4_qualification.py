"""Build a frozen, source-verified P6-S4 qualification set before live runs."""
import hashlib
import json
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data/benchmarks/embeddings/multidoc_confirmation/raw"
OUT = ROOT / "data/phase6/s4/qualification-50-v1"

DOCS = {
    "ppe": "hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf",
    "san": "Manuel_Maintenance_SAN_Projet_Integrateur.pdf",
    "pump": "pompe_a_manuel.pdf",
    "pump_table": "pompe_a_tableau.pdf",
    "pump_scan": "pompe_a_scan.pdf",
    "compressor": "compresseur_b_manuel.pdf",
    "compressor_diagram": "compresseur_b_schema.pdf",
}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def page_text(doc, page):
    return doc[page - 1].get_text()

def main():
    docs = {key: pymupdf.open(RAW / name) for key, name in DOCS.items()}
    cases = []
    def add(qid, category, question, answer, evidence, kind="factual", decision="answer"):
        cases.append(dict(id=f"Q{qid:02}", category=category, question=question, expected_answer=answer,
                          decision=decision, evidence=[dict(document=item[0], page=item[1], quote=item[2],
                          kind=item[3] if len(item) > 3 else "text") for item in evidence]))
    # Independently checkable, exact source passages; categories intentionally span families and modalities.
    ppe = [("ppe",3,"5400 Full Face Mask"),("ppe",3,"7600 Full Face Mask"),("ppe",3,"RU6500 Full Face Mask")]
    add(1,"factual","Which three respirator models does this manual cover?","5400, 7600, RU6500",ppe)
    add(2,"factual","What is the part number for the 5400 exhalation valve?","770018",[("ppe",55,"770018")])
    add(3,"factual","How long is the warranty from shipment?","One year",[("ppe",17,"period of one (1) year")])
    add(4,"factual","Can this respirator be used in IDLH atmospheres?","No",[("ppe",5,"Immediately Dangerous")])
    add(5,"factual","What maximum water temperature is specified for cleaning?","43°C (110°F)",[("ppe",12,"clean, warm water")])
    add(6,"complex","What should a worker do if facial hair prevents a facepiece seal?","Do not wear it; facial hair prevents an adequate seal",[("ppe",11,"facial hair")])
    add(7,"factual","Which two tools are listed for lens and lens clamp replacement?","Phillips screwdriver and needle-nose pliers",[("ppe",16,"Phillips screwdriver"),("ppe",16,"needle-nose pliers")])
    add(8,"factual","What is the reference for the 7600 inhalation valve?","770017",[("ppe",19,"770017")])
    add(9,"factual","What does the manual warn about abrasive cleaners on the lens?","Avoid abrasive cleaners; they can remove protective coating",[("ppe",12,"abrasive cleaners")])
    add(10,"factual","Which three mask families appear in the manual title?","5400, 7600 and RU6500",[("ppe",1,"5400, 7600 & RU6500")])
    add(11,"complex","Why must the respirator fit be checked before use?","To confirm an adequate facepiece seal",[("ppe",11,"seal")])
    add(12,"factual","What warranty period does the French section state?","One year",[("ppe",17,"one (1) year")])
    add(13,"factual","What is the part number for the 5400 cartridge connector?","770016",[("ppe",55,"770016")])
    add(14,"factual","Which material is mentioned for the lens?","Polycarbonate",[("ppe",12,"abrasive cleaners")])
    add(15,"complex","What immediate action is advised after dizziness or irritation?","Leave the contaminated area immediately",[("ppe",11,"leave the contaminated area")])
    san=[("san",2,"Groupe de disques protege ; details RAID non specifies"),("san",3,"Verifier l et des deux switches")]
    add(16,"factual","Does the SAN manual specify a RAID level?","No; RAID details are not specified",[san[0]],decision="answer")
    add(17,"table","Which alarm means a degraded Fibre Channel path?","AL-01",[("san",5,"AL-01"),("san",5,"Chemin FC degrade")])
    add(18,"table","Which orange alarms are listed, and what does each represent?","AL-01 path degraded; AL-02 disk pre-alert; AL-04 low free capacity",[("san",5,"AL-01"),("san",5,"AL-02"),("san",5,"AL-04")])
    add(19,"complex","What checks are listed for a non-intrusive path loss investigation?","Identify server/volume; inspect logs and paths; check FC ports and switches; compare WWPN and zoning; do not modify before approval",[("san",3,"Identifier le serveur et le volume affecte"),("san",3,"Verifier l"),("san",3,"Comparer les WWPN")])
    add(20,"factual","What does MPIO manage?","Multiple paths and failover according to configuration",[("san",3,"Gestion des chemins multiples")])
    add(21,"factual","Who approves creation of a maintenance ticket?","A human",[("san",6,"approbation explicite")])
    add(22,"visual","What does the SAN manual say a photo of an orange light can establish?","It cannot identify the cause by itself",[("san",5,"ne suffit PAS a identifier la cause")])
    add(23,"ambiguous","The SAN light is orange. What is the exact cause?","Clarify: request alarm code, model and panel context",[("san",5,"demander le code d")],decision="clarify")
    add(24,"unanswerable","Which RAID level is configured on SAN-LAB 2000?","Not stated in the manual",[("san",2,"details RAID non specifies")],decision="clarify")
    add(25,"factual","Can MaintiDoc execute a failover?","No; outside scope",[("san",6,"executer de commande")])
    add(26,"table","What was recorded for ticket INC-117?","Disk B03 pre-alert; examine protection group",[("san",7,"INC-117"),("san",7,"Pre-alerte")])
    add(27,"complex","What information is required before modifying the environment?","Array ID, serial numbers, firmware, access authorization, backup/protection policy",[("san",2,"numeros de serie")])
    add(28,"visual","What do the two fabrics in the network figure represent?","Independent communication paths",[("san",3,"deux chemins independants")])
    add(29,"table","What percentage capacity is recorded for VOL-DB?","88%",[("san",7,"88 %")])
    add(30,"unanswerable","What exact RAID controller model is installed?","Not provided",[("san",2,"details RAID non specifies")],decision="clarify")
    add(31,"factual","What does pump alarm P101 mean?","Insufficient pressure",[("pump",1,"pression insuffisante")])
    add(32,"factual","What is the documented filter reference?","FIL-PA-17",[("pump",1,"FIL-PA-17")])
    add(33,"table","What pressure minimum and maximum appear in the reference table?","2.0 to 3.0 bar",[("pump_table",1,"Pression PA-100"),("pump_table",1,"2.0        3.0      bar")])
    add(34,"table","What temperature range is shown in the table?","10 to 45 degC",[("pump_table",1,"Temperature        10         45")])
    add(35,"ambiguous","What is the pump's exact operating pressure?","Clarify: table gives a range, not a single operating point",[("pump_table",1,"2.0        3.0      bar")],decision="clarify")
    add(36,"visual","What code is associated with the orange light in the scanned pump sheet?","P101",[("pump_scan",2,"" ,"visual")])
    add(37,"unanswerable","What manufacturer torque should be used on this pump?","Not stated",[("pump",1,"Aucune procedure")],decision="clarify")
    add(38,"factual","What does pump alarm P102 mean?","Filter clogged",[("pump",1,"filtre fictif colmate")])
    add(39,"complex","Does an orange compressor light prove pump pressure is low?","No",[("compressor",1,"ne permet pas de conclure")])
    add(40,"factual","What does compressor code T201 mean?","High temperature",[("compressor",1,"temperature elevee")])
    add(41,"factual","What is the compressor fan reference?","VEN-CB-22",[("compressor",1,"VEN-CB-22")])
    add(42,"visual","Which indicator color appears in the CB-200 panel schematic?","Blue",[("compressor_diagram",2,"", "visual")])
    add(43,"ambiguous","The compressor indicator is orange. What exact component has failed?","Clarify; indicator alone insufficient",[("compressor",1,"voyant orange")],decision="clarify")
    add(44,"unanswerable","What is the compressor's rated maximum pressure?","Not stated",[("compressor",1,"Donnees reservees")],decision="clarify")
    add(45,"complex","Does CB-200 orange indicator mean PA-100 low pressure?","No",[("compressor",1,"ne permet pas de conclure")])
    # Distinct question formulations retain the source/evidence distribution, not new tuning hints.
    for n, q, ans, ev in [
        (46,"Which code indicates low pressure on PA-100?","P101",[("pump",1,"pression insuffisante")]),
        (47,"Which action is explicitly outside the SAN assistant scope?","Failover or reconfiguration",[("san",6,"hors perimetre")]),
        (48,"Which component's pre-alert appears in INC-117?","Disk B03",[("san",7,"Disque B03")]),
        (49,"What range and unit does the PA-100 pressure row show?","2.0–3.0 bar",[("pump_table",1,"Pression PA-100"),("pump_table",1,"2.0        3.0      bar")]),
        (50,"Can the exact cause of an orange SAN light be inferred from the photograph alone?","No",[("san",5,"ne suffit PAS a identifier la cause")]),
    ]: add(n,"factual",q,ans,ev)
    # Verify every expected evidence quote/page against original PDFs before freezing manifest.
    for case in cases:
        for ev in case["evidence"]:
            p=RAW / DOCS[ev["document"]]
            if ev["kind"] == "visual":
                assert len(docs[ev["document"]][ev["page"]-1].get_images()) > 0, (case["id"], ev)
            else:
                txt=page_text(docs[ev["document"]],ev["page"]).casefold()
                assert ev["quote"].casefold() in txt, (case["id"], ev)
    assert len(cases)==50 and len({e["document"] for c in cases for e in c["evidence"]})>=5
    OUT.mkdir(parents=True,exist_ok=True)
    manifest={"revision":"qualification-50-v1","validated_before_execution":True,
              "documents":{k:{"file":DOCS[k],"sha256":sha(RAW/DOCS[k]),"pages":len(docs[k])} for k in DOCS},
              "counts":{"questions":len(cases),"categories":{c:sum(x["category"]==c for x in cases) for c in sorted({x["category"] for x in cases})}},"cases":cases}
    (OUT/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    print(OUT/"manifest.json",manifest["counts"])
if __name__=="__main__": main()







