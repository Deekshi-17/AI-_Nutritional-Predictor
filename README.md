# AI Nutritional Predictor (Indian food)

## Architecture
Streamlit UI (app.py) -> modules (auth, nutrition and recommendations) -> SQLite + CSV; Random Forest via train_model.py.

    app.py                 pages and charts
    train_model.py         training and evaluation
    modules/auth.py        registration, login (bcrypt)
    modules/nutrition.py   references, calculation, recommendations
    database/database.py   tables and queries
    data/*.csv             food values per 100 g

## Run (Python 3.10+), from this folder
    python -m venv .venv
    .venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
    pip install -r requirements.txt
    python train_model.py
    streamlit run app.py

## Test
Register, log in, save a profile, add 3 idlis (pieces) and 1 cup sambar, check all pages.
Idli check: 3 x 40 g = 120 g, protein = 4.5 x 1.2 = 5.4 g. Also try a wrong password and quantity 0.

## Data and model limits
- The CSV is an approximate starter dataset written with AI help. It is NOT IFCT or official ICMR data.
  Verify values against IFCT 2017 before reporting results. Blank means unknown.
- Reference values follow ICMR-NIN 2020 for adults from memory; verify them too.
- Training data is synthetic and labels come from the ratio intake/reference (<0.7 Low, <=1.5 Adequate, else High).
  Near-perfect scores are expected: the model learns a rule, and a plain if-statement would do the same.
  Say this in your interview. It is not clinically validated.

## GitHub
Create an empty repository on github.com (New repository), then:

    git init
    git add .
    git commit -m "AI Nutritional Predictor"
    git branch -M main
    git remote add origin https://github.com/YOUR_USERNAME/AI_Nutritional_Predictor.git
    git push -u origin main

## Deploy
On share.streamlit.io choose Create app, pick the repository, branch main, file app.py.
The database and model are created on first start. Community Cloud storage is temporary, so accounts and
logs can be lost on restart. For real use, move to hosted PostgreSQL (Supabase or Neon).
