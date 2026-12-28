"""Turn a prescription's full description into the generic drug name.

"24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet"  ->  "metformin"
"Acetaminophen 325 MG / oxyCODONE Hydrochloride 5 MG Oral Tablet"    ->  "acetaminophen + oxycodone"
"""
import re

# Products sold under a brand name only. The description never says what is inside.
BRANDS = {
    "camila": "norethindrone", "errin": "norethindrone", "jolivette": "norethindrone",
    "estrostep": "ethinyl estradiol + norethindrone", "norinyl": "mestranol + norethindrone",
    "levora": "ethinyl estradiol + levonorgestrel", "seasonique": "ethinyl estradiol + levonorgestrel",
    "ortho tri-cyclen": "ethinyl estradiol + norgestimate", "trinessa": "ethinyl estradiol + norgestimate",
    "yaz": "drospirenone + ethinyl estradiol", "natazia": "dienogest + estradiol valerate",
    "nuvaring": "ethinyl estradiol + etonogestrel",
    "mirena": "levonorgestrel", "kyleena": "levonorgestrel", "liletta": "levonorgestrel",
    "verzenio": "abemaciclib", "pulmozyme": "dornase alfa", "vitamin b 12": "cyanocobalamin",
}
STRENGTH = re.compile(r"\b\d[\d.,]*\s*(mg|mcg|g|ml|unt|meq|hr|actuat|day)?(/(\d+\s*)?(mg|ml|hr|actuat|g))*\b", re.I)
FORMS = re.compile(r"\b(oral|tablets?|capsules?|chewable|extended|delayed|release|injection|injectable|injector|"
                   r"solution|suspension|prefilled|syringe|pen|auto-|metered|dose|dry|powder|inhaler|inhalation|"
                   r"inhalant|mucosal|spray|topical|cream|transdermal|system|patch|drug|implant|vaginal|ring|"
                   r"intrauterine|pack|abuse-deterrent|nda\d+|24hr|modified|porcine)\b", re.I)
SALTS = re.compile(r"\b(hydrochloride|hydrocholoride|hydrobromide|sulfate|sodium|potassium|succinate|acetate|"
                   r"maleate|bitartrate|monohydrate|propionate|bromide|human|regular|isophane|macrocrystals)\b", re.I)
KEEP_WHOLE = {"ferrous sulfate", "sodium chloride", "calcium carbonate"}


def generic_name(description):
    """Return the generic name, or None if the description is blank."""
    text = (description or "").strip().lower()
    if not text:
        return None
    for brand, generic in BRANDS.items():
        if text.startswith(brand):
            return generic
    text = re.sub(r"\[[^\]]*\]|\([^)]*\)", " ", text)     # brand names and notes in brackets
    text = STRENGTH.sub(" ", text)
    names = set()
    for part in text.split("/"):
        part = " ".join(FORMS.sub(" ", part).split())
        if part not in KEEP_WHOLE:
            part = " ".join(SALTS.sub(" ", part).split()) or part
        part = part.strip(" -+,.")
        if part:
            names.add(part)
    return " + ".join(sorted(names)) or text


def make_drug_table(db):
    """One generic name for every description that appears in the prescriptions."""
    descriptions = [row[0] for row in db.execute("SELECT DISTINCT DESCRIPTION FROM raw_medications").fetchall()]
    db.execute("CREATE OR REPLACE TABLE drug_names (description VARCHAR, drug VARCHAR)")
    if descriptions:
        db.executemany("INSERT INTO drug_names VALUES (?, ?)", [(d, generic_name(d)) for d in descriptions])
