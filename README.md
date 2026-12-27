# Updated startup and login

**Use `START_WEBSITE.bat` or `py -3.11 start.py` from the project root.** See [QUICK_START.md](QUICK_START.md) for account setup, one-server operation and limitations. The older instructions below describe the previous development workflow and may mention removed chatbot functionality.

# Smart Agriculture — executable academic reference

## Verified datasets
Crop/fertilizer: 4,513 rows, 11 columns originally, five Maharashtra districts, 16 crops, 19 fertilizers, no missing or exact duplicate records. `Link` removed.
Yield: 19,689 rows, 10 columns, 55 crops, 30 states, 6 seasons, no missing or exact duplicate records. Seasons are whitespace-normalized. **Yield target unit is not independently documented; do not present as tonnes/hectare.** The training script excludes `Production` (near-direct outcome leakage), `Fertilizer`, and `Pesticide` (not reliably known at inference). Models train on independent files.

## Architecture
React/Vite + React Router + Tailwind + Recharts + react-i18next → Axios REST → FastAPI/Pydantic → scikit-learn persisted pipelines → SQLite (SQLAlchemy). Hosted AI chat requests originate only from backend.

## Windows PowerShell quick start
```powershell
Expand-Archive .\smart-agriculture-tested.zip -DestinationPath . -Force
cd .\smart-agriculture
Copy-Item .env.example .env
# Edit .env: optionally set OPENAI_API_KEY, set ADMIN_TOKEN to a secret
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
# The uploaded datasets are already included in backend/datasets/.
# For replacements, copy your CSVs there with these exact filenames:
# Copy-Item 'C:\path\Crop and fertilizer dataset.csv' '.\datasets\crop_fertilizer.csv'
# Copy-Item 'C:\path\crop_yield.csv' '.\datasets\crop_yield.csv'
# Models are included; retraining is optional. To retrain: python -m ml.train_all
python init_db.py
python -m pytest -q
uvicorn app.main:app --reload --port 8000
```
Open **another PowerShell window**:
```powershell
cd .\smart-agriculture\frontend
npm ci
npm run test:static
npm test
npm run build
npm run dev
```
Open http://localhost:5173 (API docs: http://localhost:8000/docs).

For Docker: `docker compose up --build`; model artifacts included when zip is extracted. Set `VITE_API_URL` or change frontend proxy for nonlocal production deployments; local Vite proxy forwards `/api` to localhost:8000. Docker frontend proxy is set via `API_PROXY_TARGET=http://backend:8000` in Compose.

## Workflow
1. `python -m ml.train_all` trains all four candidate estimators for each of three independent tasks.
2. Crop/fertilizer: 80:20 split, stratification when possible, macro F1 selection, accuracy/precision/recall/confusion matrices.
3. Yield: 80:20 split; reproducible 4,500-row training sample used for practicality (the **entire** untouched ~3,938-row holdout remains for test evaluation), three-fold CV RMSE on training sample; best estimator then fit and evaluated on the holdout. Change/remove the sample cap in `backend/ml/training.py` for a longer full-data experiment.
4. Predictions are produced by saved Pipeline objects without retraining; history in SQLite.
5. Admin can retrain asynchronously via FastAPI BackgroundTasks (local-development mechanism, not durable queue; jobs will be lost if process restarts). On successful completion the model pointer changes. Production deployment requires a durable worker, atomic filesystem transactions and distributed training lock.
6. Report generation combines selected **separate** predictions, without implying statistical linkage. PDF uses reportlab. Marathi/Hindi PDF requires an embedded Devanagari TTF installed as `backend/fonts/NotoSansDevanagari-Regular.ttf` (download directly from a reputable font provider; font not redistributed). For full Devanagari shaping, consider browser print to PDF if ReportLab output glyph shaping is inadequate.
7. Chat requires a configured OpenAI-compatible API key, has a per-process rate limit, stores message history, uses verified server prediction IDs (not client-supplied context), and otherwise returns HTTP 503 with static help available.

## Security / limitations
Admin requires a bearer token stored only in `.env`; predictions/history/reports are unprotected in the provided local academic prototype (not deployable as-is for multi-user private use). Use user authentication, per-user authorization, HTTPS, audit logging, secure backup, robust rate limiting, proper CORS restrictions and durable job queue before public launch. Local filesystem datasets/models and SQLite need volume persistence. AI answers can be wrong. Input option ranges are based on the dataset and are not agronomic recommended ranges. The data may be synthetic or patterned, especially suspicious 100% crop F1; independent external and farm validation is essential. Cross-validation split on a crop dataset with closely related rows may inflate metrics. OpenAI API might incur costs.

## Endpoints
`GET /api/health`, `/api/config/options`, `/api/models/status`, `/api/models/{crop|fertilizer|yield}/metrics`, `/api/models/{crop|fertilizer}/confusion-matrix`, `/api/models/yield/plots-data`, `/api/history`, `/api/reports`; `POST /api/predict/{crop|fertilizer|yield}`, `/api/chat`, `/api/reports`; `GET /api/reports/{id}`, `/api/reports/{id}/pdf?language=en`; admin `POST /api/admin/models/{kind}/retrain`, `GET /api/admin/training-jobs/{id}`.

## What is not finished for production
Migrations use `Base.metadata.create_all()` (not Alembic); no user accounts or authorization ownership. Marathi/Hindi translation covers general UI labels and a core set of crop display values but not the full dataset's 55 yield crops, full error messages, charts, or all generated reports. Microphone speech input not implemented. Hosted API chat was not live-tested without an API credential. PDF Devanagari font must be installed manually. Docker proxy requires adjustment. Frontend E2E tests and responsive browser QA should be performed before claiming deployment-ready. This is a runnable local academic project, not audited production software.


## Farmer-facing interface update (October 2026)
The ML Analysis navigation item and dashboard card have been removed from the farmer interface, and model probabilities are no longer displayed in the prediction card. Backend training metrics remain available through the API for academic evaluation.

### Configure the real AI chatbot (optional)
The chatbot requires a valid configured provider API key, an internet connection, and an account with API access/billing. An OpenAI-compatible API can be configured through OPENAI_BASE_URL and OPENAI_MODEL. It will **not** generate responses without a working external provider.

From PowerShell in `smart-agriculture/backend`:

```powershell
Copy-Item ../.env.example .env
notepad .env
```

In that file, set `OPENAI_API_KEY` to **your own** key; keep `OPENAI_MODEL=gpt-4.1-mini` or use a supported model in your account. Save the file and restart Uvicorn (`Ctrl+C`, then `uvicorn app.main:app --reload`). Do **not** place the key in React files, `VITE_` variables or commit it to Git. Test at `http://localhost:8000/docs`, endpoint `POST /api/chat`, body:

```json
{"message":"What is soil pH?","language":"en"}
```

The AI service may return an availability error if the key is missing, revoked, network access is blocked, the quota is exhausted or the selected model is inaccessible. Predictions do not require an OpenAI API key.

To apply the interface update, stop `npm run dev`, replace your extracted project with the updated archive, then run `npm install` and `npm run dev` from `frontend`. Existing database history is not automatically migrated between extractions. Back up `backend/agriculture.db` before replacing your project directory if you want to preserve previous predictions.

## October 2026 software quality audit

See `AUDIT_REPORT.md` for the detailed test matrix and root causes. The package is a **code patch with preserved trained models and CSVs**, not a production security certification. Automated backend API tests: 36 passed. Static frontend checks: 10 passed. All 3 end-to-end training functions completed successfully on the supplied datasets in an isolated audit directory. The FastAPI server also passed HTTP health/configuration/status/history/reports/docs smoke checks and an English report PDF was visually inspected. The full Vite browser build was **not** verified in the audit Linux environment because the uploaded `node_modules` contains Windows-only native binaries and online dependency installation was unavailable; a clean `npm ci` on your Windows computer is essential.

The original user upload included `.env` files containing credentials. **The fixed zip intentionally excludes `.env`, local `.venv`, `node_modules` and `backend/agriculture.db`.** Rotate the previously shared API key and admin token if they were real. To keep existing prediction history, back up and copy your own `backend/agriculture.db` into the new project (local personal use only). Create a fresh root `.env` from `.env.example` and put the new credentials there. If you also create `backend/.env`, note that its values override root `.env` values. `.dockerignore` now prevents baking local credentials and the database into Docker images.

Models from the supplied archive were serialized with **scikit-learn 1.9.0**; `requirements.txt` pins this version to reduce cross-version unpickling problems. The provided datasets/artifacts currently select **Random Forest for all three tasks**; do not state Decision Tree won fertilizer classification based on an older experiment without rerunning that exact evaluation. Crop results with near-perfect scores require independent data validation.

Direct Marathi/Hindi server PDF download still needs an installed compatible Devanagari font (`backend/fonts/NotoSansDevanagari-Regular.ttf`). If it is not installed, the website displays the requested report in the selected language and the **Print → Save as PDF** browser option can be used instead. PDF text rendering and shaping depend on browser/font support.

### Recommended Windows verification after extraction

1. Run the backend from `backend` (Python 3.11 is recommended) using `py -3.11 -m venv .venv`, activate it, install `requirements.txt`, then `python -m pytest -q` and `uvicorn app.main:app --reload --port 8000`.
2. Open another terminal in `frontend` and execute `npm ci`, `npm run test:static`, `npm test`, `npm run build`, `npm run dev`.
3. In Chrome or Edge open `http://localhost:5173`: submit valid and invalid crop, fertilizer and yield forms; follow the crop→fertilizer button; check history, generate and print reports; switch Marathi/Hindi/English; open the chatbot with a **new** API key; verify admin retraining only with your secret token.
4. Check Chrome Developer Tools → Console and Network for browser-only issues. If the frontend errors, share the Console output, backend terminal errors and the failing URL (never share API keys).
