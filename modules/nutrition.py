import pandas as pd
from database.database import query, foods

# key: (label, unit, male, female). Adult (19-50) values based on ICMR-NIN 2020,
# sedentary, non-pregnant. Verify against the published tables before citing.
REF = {"protein": ("Protein","g",54,46), "fibre": ("Dietary fibre","g",32,25),
 "iron": ("Iron","mg",19,29), "calcium": ("Calcium","mg",1000,1000),
 "vit_a": ("Vitamin A","µg RAE",1000,840), "b12": ("Vitamin B12","µg",2.2,2.2),
 "vit_c": ("Vitamin C","mg",80,65), "vit_d": ("Vitamin D","µg",15,15),
 "b6": ("Vitamin B6","mg",1.9,1.9), "folate": ("Folate (B9)","µg",300,220),
 "potassium": ("Potassium","mg",3500,3500), "magnesium": ("Magnesium","mg",440,370),
 "zinc": ("Zinc","mg",17,13.2)}

def grams(food, qty, unit, table):
    if unit in ("grams", "millilitres"): return qty  # ml treated as 1 g
    weight = table.at[food, "cup_g" if unit == "cups" else "piece_g"]
    return None if pd.isna(weight) else qty * weight

def get_logs(uid, day):
    return pd.DataFrame(query("SELECT food,quantity,unit FROM logs WHERE user_id=? AND day=? ORDER BY id",
                              (uid, day)), columns=["food","quantity","unit"])

def analyse(logs, gender, model):
    table = foods()
    g = pd.Series([grams(r.food, r.quantity, r.unit, table) for r in logs.itertuples()], dtype=float)
    vals = table.loc[logs.food, ["kcal", *REF]].reset_index(drop=True)
    total = vals.mul(g / 100, axis=0).sum(min_count=1)
    rows = []
    for key, (label, unit, m, f) in REF.items():
        ref = m if gender == "Male" else f
        intake = total[key]
        coverage = g[vals[key].notna()].sum() / g.sum() * 100
        pct = intake / ref * 100
        if pd.isna(intake): status = "No data"
        else:
            x = pd.DataFrame([[intake, ref, intake / ref]], columns=["intake","reference","ratio"])
            status = model.predict(x)[0]
            if coverage < 100 and status == "Low": status = "Incomplete data"
        rows.append((key, label, unit, intake, ref, pct, status, coverage))
    out = pd.DataFrame(rows, columns=["key","Nutrient","Unit","Intake","Reference","Percent","Status","Data coverage %"])
    return out, total["kcal"]

def save_results(uid, day, gender, model):
    query("DELETE FROM results WHERE user_id=? AND day=?", (uid, day), False)
    logs = get_logs(uid, day)
    if logs.empty: return
    for r in analyse(logs, gender, model)[0].itertuples():
        query("INSERT INTO results VALUES(?,?,?,?,?,?,?)",
              (uid, day, r.Nutrient, r.Intake, r.Reference, r.Percent, r.Status), False)

def recommend(result, veg_only):
    table = foods()
    if veg_only: table = table[table.veg == 1]
    recs = []
    for r in result[result.Status == "Low"].itertuples():
        amount = (table[r.key] * table.serving_g / 100).dropna()
        for food, value in amount[amount > 0].nlargest(3).items():
            share = value / r.Reference * 100
            recs.append((r.Nutrient, food, f"{table.at[food,'serving_g']:.0f} g",
                         f"{value:.2f} {r.Unit}", f"Adds about {share:.0f}% of your daily reference."))
    return pd.DataFrame(recs, columns=["Nutrient","Food","Quantity","Contribution","Why"])
