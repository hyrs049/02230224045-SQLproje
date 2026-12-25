# SQL Injection Tespiti
Makine öğrenmesi (karakter n-gram TF-IDF) ile sorguların SQLi içerip içermediğini tespit eden Flask uygulaması.

## Kurulum
    python -m venv .venv
    .venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
    pip install -r requirements.txt
    python app.py                   # http://127.0.0.1:5000

Analizi yeniden çalıştırmak için: `jupyter notebook analiz_ve_model.ipynb`

## API
- POST /api/analyze, POST /api/quick  (gövde: {"query": "..."})
- GET, DELETE /api/history
- GET /api/metrics

## Veri seti
Modified_SQL_Dataset.csv: https://github.com/ankitkumarhello20/sql-injection-detection-using-Machine-Learning-Techniques

## Sınırlılıklar
Skorlar bu veri setine özgüdür. Bu sistem parametreli sorguların yerini tutmaz.

Veri setinde kısa düz metinler SQLi'ye, bazı UNION sorguları normale yakın öğrenildiği için son karara küçük bir kural katmanı eklenmiştir. Tablodaki metrikler yalnızca modellere aittir.
