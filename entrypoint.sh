pip install --no-cache-dir -r requirements.txt
# timeout: gunicorn default 30s matches PyMongo default server selection (30s) and
# can cause WORKER TIMEOUT. Keep above Mongo's serverSelectionTimeoutMS in db.py.
gunicorn -w 1 -b 0.0.0.0:8080 --timeout 120 --graceful-timeout 30 "main:app"
