import os
from flask import Flask, render_template, jsonify, request
import pandas as pd, numpy as np, warnings
from decimal import Decimal
from datetime import date, datetime
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score

warnings.filterwarnings("ignore")
app = Flask(__name__)

# ---------- PostgreSQL connection ----------
engine = create_engine(URL.create(
    "postgresql+psycopg2", username="postgres", password=os.environ.get("DB_PASSWORD", "postgres"),
    host="localhost", port=5432, database="sports_analytics"))

def q(sql, **params):
    with engine.connect() as c:
        res = c.execute(text(sql), params).mappings().all()
    out = []
    for r in res:
        d = {}
        for k, v in r.items():
            if isinstance(v, Decimal): v = float(v)
            elif isinstance(v, (datetime, date)): v = str(v)
            d[k] = v
        out.append(d)
    return out

# ---------- Load matches ----------
df = pd.read_sql("""
    SELECT m.match_date, ht.team_name AS home_team, aw.team_name AS away_team,
           m.home_score, m.away_score, m.neutral
    FROM matches m
    JOIN teams ht ON ht.team_id = m.home_team_id
    JOIN teams aw ON aw.team_id = m.away_team_id
    ORDER BY m.match_date, m.match_id""", engine)

# ---------- Elo ratings ----------
K, HOME_ADV = 30, 100
elo, he, ae = {}, [], []
for r in df.itertuples():
    rh, ra = elo.get(r.home_team, 1500), elo.get(r.away_team, 1500)
    he.append(rh); ae.append(ra)
    adv = 0 if r.neutral else HOME_ADV
    exp_h = 1 / (1 + 10 ** ((ra - (rh + adv)) / 400))
    s = 1 if r.home_score > r.away_score else (0.5 if r.home_score == r.away_score else 0)
    elo[r.home_team] = rh + K * (s - exp_h)
    elo[r.away_team] = ra - K * (s - exp_h)
df["home_elo"], df["away_elo"] = he, ae

# ---------- K-Means (k=3) ----------
h = df[["home_team", "home_score", "away_score"]].set_axis(["team", "gf", "ga"], axis=1)
a = df[["away_team", "away_score", "home_score"]].set_axis(["team", "gf", "ga"], axis=1)
tm = pd.concat([h, a])
tm["win"] = (tm.gf > tm.ga).astype(int)
tf = tm.groupby("team").agg(played=("win", "size"), win_pct=("win", "mean"),
                            gf_pm=("gf", "mean"), ga_pm=("ga", "mean"))
tf["elo"] = pd.Series(elo)
tf = tf[tf.played >= 100]
X = StandardScaler().fit_transform(tf[["win_pct", "gf_pm", "ga_pm", "elo"]])
tf["cluster"] = KMeans(n_clusters=3, n_init=10, random_state=42).fit_predict(X)
order = tf.groupby("cluster")["elo"].mean().sort_values(ascending=False).index
tf["group"] = tf["cluster"].map(dict(zip(order, ["Elite", "Mid-tier", "Weak"])))

# ---------- Random Forest ----------
df["match_date"] = pd.to_datetime(df["match_date"])
df["elo_diff"] = df.home_elo - df.away_elo
df["neutral_int"] = df.neutral.astype(int)
df["result"] = np.where(df.home_score > df.away_score, "Home Win",
               np.where(df.home_score == df.away_score, "Draw", "Away Win"))
FEATS = ["home_elo", "away_elo", "elo_diff", "neutral_int"]
data = df[df.match_date >= "1950-01-01"]
train, test = data[data.match_date < "2018-01-01"], data[data.match_date >= "2018-01-01"]
rf = RandomForestClassifier(n_estimators=300, max_depth=8, random_state=42, n_jobs=-1)
rf.fit(train[FEATS], train["result"])
RF_ACC = round(accuracy_score(test["result"], rf.predict(test[FEATS])), 3)

print("Model trained. RF accuracy =", RF_ACC)

# ---------- Routes ----------
@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/top")
def top():
    return jsonify(q("""SELECT team_name, played, wins, draws, losses, win_pct::float AS win_pct,
        RANK() OVER (ORDER BY win_pct DESC) AS rank_no
        FROM team_stats WHERE played >= 100 ORDER BY rank_no LIMIT 10"""))

@app.route("/api/teams")
def teams():
    return jsonify(sorted(tf.index.tolist()))

@app.route("/api/h2h")
def h2h():
    return jsonify(q("SELECT * FROM head_to_head(:a, :b)",
                     a=request.args["a"], b=request.args["b"])[0])

@app.route("/api/audit")
def audit():
    return jsonify(q("SELECT * FROM match_audit ORDER BY audit_id DESC LIMIT 20"))

@app.route("/api/clusters")
def clusters():
    t = tf.reset_index()[["team", "group", "elo", "win_pct", "gf_pm", "ga_pm"]].round(2)
    summ = tf.groupby("group")[["win_pct", "gf_pm", "ga_pm", "elo"]].mean().round(2).reset_index()
    return jsonify({"teams": t.to_dict("records"), "summary": summ.to_dict("records")})

@app.route("/api/predict")
def predict():
    t1, t2 = request.args["a"], request.args["b"]
    neutral = int(request.args.get("neutral", 0))
    e1, e2 = elo[t1], elo[t2]
    x = pd.DataFrame([[e1, e2, e1 - e2, neutral]], columns=FEATS)
    probs = dict(zip(rf.classes_, rf.predict_proba(x)[0]))
    return jsonify({"home_elo": round(e1), "away_elo": round(e2),
                    "home_win": round(probs.get("Home Win", 0) * 100, 1),
                    "draw": round(probs.get("Draw", 0) * 100, 1),
                    "away_win": round(probs.get("Away Win", 0) * 100, 1)})

@app.route("/api/info")
def info():
    return jsonify({"rf_accuracy": RF_ACC, "matches": len(df), "teams": len(elo)})

if __name__ == "__main__":
    app.run(debug=False)
