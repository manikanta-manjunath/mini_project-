# LITHIO Prediction Lab

LITHIO estimates Li, Co, Ni, and Mn recovery from typed leaching conditions or
a CSV with up to 100 rows. The bundled models were trained on synthetic data.

## Run locally

From the repository root, create an environment with Python 3.11 or later and
start the API.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, run `./LITHIO/run.sh` and open the
[Prediction Lab](http://localhost:3000/lab/). Select **Use example** and
**Run predictions**, or choose **Upload CSV batch** and use a file from
[`examples/`](examples/).

The local build calls `http://127.0.0.1:8000`. To use another backend, set
`NEXT_PUBLIC_API_BASE_URL` before rebuilding the lab. If the API restricts
CORS origins, include the LITHIO site's origin in `ALLOWED_ORIGINS`.

## Rebuild the lab

The editable frontend is in [`prediction-lab/`](../prediction-lab/). The site
serves its static export from `LITHIO/lab/`. With Node.js installed, run these
commands from the repository root.

```sh
cd prediction-lab
npm ci
npm test
npm run build:lab
rsync -a --delete out/ ../LITHIO/lab/
```

Run `python -m pytest backend/tests` from the repository root to check the API.
See the [backend guide](../backend/README.md#predict-from-a-csv) for CSV columns,
the upload format, and validation behavior.
