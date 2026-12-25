import json, re, sqlite3, datetime
import joblib
from flask import Flask, jsonify, request

app = Flask(__name__, static_folder="static")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
model = joblib.load("model/model.joblib")
metrics = json.load(open("model/metrics.json", encoding="utf-8"))
RULES = [  # (açıklama, ağırlık, desen)
    ("UNION SELECT ile veri çekme", 3, r"\bunion\b[\s\S]{0,40}?\bselect\b"),
    ("Her zaman doğru koşul", 2, r"\b(or|and)\b\s+['\"]?(\w+)['\"]?\s*=\s*['\"]?\2\b"),
    ("Zaman tabanlı gecikme", 3, r"\b(sleep|benchmark|pg_sleep)\s*\(|waitfor\s+delay"),
    ("Yıkıcı ikinci komut", 3, r";\s*(drop|delete|update|insert|alter|exec)\b"),
    ("Sistem tablosu erişimi", 2, r"information_schema|sysobjects|pg_catalog"),
    ("SQL yorumu", 1, r"--|/\*|#\s*$"),
    ("Tırnakla ifadeden çıkış", 1, r"['\"]\s*(\)|;|\bor\b|\band\b|--)"),
]


WORD = r"[^\W_]+(?:['’][^\W_]+)?"
PLAIN = re.compile(rf"{WORD}(?:[ .,!?]+{WORD})*[.!?]?")
KEYWORDS = re.compile(r"\b(select|union|drop|insert|update|delete|or|and|exec|sleep|from|where)\b", re.I)


def db():
    c = sqlite3.connect("history.db")
    c.execute("CREATE TABLE IF NOT EXISTS h(id INTEGER PRIMARY KEY, time TEXT, query TEXT,"
              " sqli INT, confidence REAL, severity TEXT)")
    return c


def findings(q):
    out = []
    for name, weight, pattern in RULES:
        m = re.search(pattern, q, re.I)
        if m:
            out.append({"name": name, "weight": weight, "match": m.group(0)})
    return out


def read_query():
    body = request.get_json(silent=True)
    q = body.get("query") if isinstance(body, dict) else None
    return q.strip() if isinstance(q, str) else ""


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.post("/api/quick")
def quick():
    f = findings(read_query())
    score = sum(x["weight"] for x in f)
    return jsonify(level="danger" if score >= 2 else "warn" if score else "safe", findings=f)


@app.post("/api/analyze")
def analyze():
    q = read_query()
    if not q:
        return jsonify(error="Sorgu boş olamaz."), 400
    p = float(model.predict_proba([q])[0][1])
    f = findings(q)
    worst = max((x["weight"] for x in f), default=0)
    # Veri seti yanlılığını düzelten kural katmanı
    if worst >= 3:
        sqli, source = True, "kural (güçlü saldırı kalıbı)"
    elif PLAIN.fullmatch(q) and not KEYWORDS.search(q):
        sqli, source = False, "kural (düz metin)"
    else:
        sqli, source = p >= 0.5, "model"
    severity = ("yüksek" if worst >= 3 else "orta" if worst == 2 or p >= 0.9 else "düşük") if sqli else "yok"
    with db() as c:
        c.execute("INSERT INTO h(time,query,sqli,confidence,severity) VALUES(?,?,?,?,?)",
                  (datetime.datetime.now().isoformat(" ", "seconds"), q, sqli, p, severity))
    return jsonify(sqli=sqli, confidence=p, source=source, severity=severity, findings=f)


@app.get("/api/history")
def history():
    with db() as c:
        rows = c.execute("SELECT time,query,sqli,confidence,severity FROM h ORDER BY id DESC").fetchall()
    keys = ("time", "query", "sqli", "confidence", "severity")
    return jsonify([dict(zip(keys, r)) for r in rows])


@app.delete("/api/history")
def clear():
    with db() as c:
        c.execute("DELETE FROM h")
    return jsonify(ok=True)


@app.get("/api/metrics")
def get_metrics():
    return jsonify(metrics)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
