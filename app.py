import datetime as dt, difflib, json
import joblib, pandas as pd, plotly.express as px, streamlit as st
from database.database import init_db, query, foods
from modules import auth, nutrition as nt
from train_model import train, PATH

st.set_page_config("AI Nutritional Predictor", "🥗", layout="wide")
st.markdown("""<style>[data-testid="stMetric"]{background:#fff;border:1px solid #d9e5d3;
border-radius:14px;padding:14px}h1,h2{color:#2f5e45}</style>""", unsafe_allow_html=True)

@st.cache_resource
def setup():
    init_db()
    try: return joblib.load(PATH)
    except Exception: return train()

model, table = setup(), foods()
COLORS = {"Low":"#C8463D","Adequate":"#3F8F5F","High":"#E08A24","Incomplete data":"#999999","No data":"#cccccc"}

if "user" not in st.session_state:
    st.title("AI Nutritional Predictor")
    st.write("Understand your estimated daily intake from Indian food.")
    t1, t2 = st.tabs(["Login", "Register"])
    with t1, st.form("login"):
        email = st.text_input("Email")
        pw = st.text_input("Password", type="password")
        if st.form_submit_button("Log in"):
            user = auth.login(email, pw)
            if user:
                st.session_state.user = user
                st.rerun()
            st.error("Email or password is incorrect.")
    with t2, st.form("register"):
        name = st.text_input("Full name")
        email2 = st.text_input("Email address")
        p1 = st.text_input("Create password", type="password")
        p2 = st.text_input("Confirm password", type="password")
        if st.form_submit_button("Create account"):
            error = auth.register(name, email2, p1, p2)
            if error: st.error(error)
            else: st.success("Account created. Open the Login tab.")
    st.stop()

uid, username = st.session_state.user
page = st.sidebar.radio("Go to", ["Dashboard","My Profile","Food Diary","Nutritional Analysis",
                                  "Indian Food Recommendations","History"])
if st.sidebar.button("Logout"):
    st.session_state.clear()
    st.rerun()
st.title(page)
rows = query("SELECT age,height,weight,gender FROM profiles WHERE user_id=?", (uid,))
profile = rows[0] if rows else None

if page == "My Profile":
    age0, h0, w0, g0 = profile or (21, 165.0, 60.0, "Female")
    with st.form("profile"):
        age = st.number_input("Age (reference values cover 19 to 50)", 19, 50, age0)
        h = st.number_input("Height (cm)", 100.0, 250.0, h0)
        w = st.number_input("Weight (kg)", 25.0, 250.0, w0)
        gender = st.selectbox("Gender (selects reference values)", ["Female","Male"], int(g0 == "Male"))
        if st.form_submit_button("Save profile"):
            query("INSERT OR REPLACE INTO profiles VALUES(?,?,?,?,?)", (uid, age, h, w, gender), False)
            for (d,) in query("SELECT DISTINCT day FROM logs WHERE user_id=?", (uid,)):
                nt.save_results(uid, d, gender, model)
            st.rerun()
    if profile:
        bmi = w0 / (h0 / 100) ** 2
        cat = "Underweight" if bmi < 18.5 else "Normal" if bmi < 25 else "Overweight" if bmi < 30 else "Obesity"
        st.metric("BMI", f"{bmi:.1f}", cat, delta_color="off")
    st.stop()

if not profile:
    st.info(f"Welcome, {username}. Save your details in My Profile to begin.")
    st.stop()
gender = profile[3]

if page == "History":
    hist = pd.DataFrame(query("SELECT day,nutrient,intake,reference,percent,status FROM results "
        "WHERE user_id=? ORDER BY day", (uid,)), columns=["Day","Nutrient","Intake","Reference","Percent","Status"])
    if hist.empty: st.info("No history yet. Add food in Food Diary.")
    else:
        pick = st.multiselect("Compare nutrients", hist.Nutrient.unique(), ["Iron","Calcium","Protein"])
        st.plotly_chart(px.line(hist[hist.Nutrient.isin(pick)], x="Day", y="Percent", color="Nutrient", markers=True))
        st.subheader("Past analyses")
        st.dataframe(hist, hide_index=True)
        st.subheader("Foods eaten")
        st.dataframe(pd.DataFrame(query("SELECT day,food,quantity,unit FROM logs WHERE user_id=? ORDER BY day DESC",
                     (uid,)), columns=["Day","Food","Quantity","Unit"]), hide_index=True)
        st.caption("To edit or delete entries, choose that date in Food Diary.")
    st.stop()

day = str(st.date_input("Date", dt.date.today()))
logs = nt.get_logs(uid, day)
UNITS = ["grams","millilitres","cups","pieces"]

if page == "Food Diary":
    typed = st.text_input("Search (spelling can be approximate)").lower().strip()
    names = list(table.index)
    if typed:
        lookup = {a: n for n in names for a in [n.lower(), *str(table.at[n, "aliases"]).split()]}
        hits = [lookup[m] for m in difflib.get_close_matches(typed, lookup, 5, 0.6)]
        hits += [n for a, n in lookup.items() if typed in a]
        names = list(dict.fromkeys(hits))
        if not names: st.warning("No match in the starter dataset. Try another name.")
    with st.form("add", clear_on_submit=True):
        food = st.selectbox("Food", names)
        qty = st.number_input("Quantity", 0.0, 5000.0, 1.0)
        unit = st.selectbox("Unit", UNITS, 2)
        if st.form_submit_button("Add food"):
            if not food or qty <= 0 or nt.grams(food, qty, unit, table) is None:
                st.error("Choose a food, a quantity above 0, and a unit that suits it (or use grams).")
            else:
                query("INSERT INTO logs(user_id,day,food,quantity,unit) VALUES(?,?,?,?,?)",
                      (uid, day, food, qty, unit), False)
                nt.save_results(uid, day, gender, model)
                st.rerun()
    st.subheader("Entries for this date")
    st.caption("Edit cells, or select rows and press delete. Then save.")
    edited = st.data_editor(logs, num_rows="dynamic", hide_index=True, key=f"ed{day}", column_config={
        "food": st.column_config.SelectboxColumn("Food", options=list(table.index), required=True),
        "quantity": st.column_config.NumberColumn("Quantity", min_value=0.1, required=True),
        "unit": st.column_config.SelectboxColumn("Unit", options=UNITS, required=True)})
    if st.button("Save changes"):
        items = list(edited.itertuples(index=False))
        if any(pd.isna(r.food) or pd.isna(r.unit) or not r.quantity > 0
               or nt.grams(r.food, r.quantity, r.unit, table) is None for r in items):
            st.error("Fill every cell and use a unit that suits the food (or grams).")
        else:
            query("DELETE FROM logs WHERE user_id=? AND day=?", (uid, day), False)
            for r in items:
                query("INSERT INTO logs(user_id,day,food,quantity,unit) VALUES(?,?,?,?,?)",
                      (uid, day, r.food, float(r.quantity), r.unit), False)
            nt.save_results(uid, day, gender, model)
            st.rerun()
    st.stop()

if logs.empty:
    st.info("No food logged for this date. Add some in Food Diary.")
    st.stop()
res, kcal = nt.analyse(logs, gender, model)
st.caption("Estimated dietary intake from your log. Not a diagnosis; a partial day will look low.")

if page == "Dashboard":
    cards = [("Calories", f"{kcal:.0f} kcal")] + [(r.Nutrient, f"{r.Intake:.1f} {r.Unit}")
             for r in res.itertuples() if r.key in ("protein","iron","calcium","vit_a","b12","vit_c")]
    for i, (label, value) in enumerate(cards):
        if i % 4 == 0: cols = st.columns(4)
        cols[i % 4].metric(label, value)
    counts = res.Status.value_counts().reset_index()
    st.plotly_chart(px.pie(counts, names="Status", values="count", color="Status",
                           color_discrete_map=COLORS, title="Nutrients by status"))
    fig = px.bar(res, x="Percent", y="Nutrient", color="Status", orientation="h",
                 color_discrete_map=COLORS, title="Intake as % of daily reference")
    fig.add_vline(x=100, line_dash="dash")
    st.plotly_chart(fig)
elif page == "Nutritional Analysis":
    st.dataframe(res.drop(columns="key").round(2), hide_index=True)
    st.caption("Low: under 70%. Adequate: 70 to 150%. High: over 150% (project convention, not a safety limit). "
               "Incomplete data: some foods lack a value, so the total is a minimum.")
    mfile = PATH.parent / "metrics.json"
    if mfile.exists():
        with st.expander("Model evaluation"):
            m = json.loads(mfile.read_text())
            st.dataframe(pd.DataFrame(m["report"]).T)
            st.dataframe(pd.DataFrame(m["confusion_matrix"], m["labels"], m["labels"]))
else:
    veg = st.toggle("Vegetarian only", True)
    recs = nt.recommend(res, veg)
    if recs.empty: st.success("No nutrient with complete data is below the threshold.")
    else:
        st.dataframe(recs, hide_index=True)
        st.info("Vitamin C foods (amla, guava, lemon) eaten with plant iron foods improve absorption.")
    st.caption("Food ideas only. For supplements or health concerns, see a doctor or dietitian.")
