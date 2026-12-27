# Smart Agriculture — Software Testing and Debugging Report

**Audit date:** 19 October 2026  
**Input:** `smart-agriculture.zip`  
**Output:** repaired source archive with the same two CSV datasets and saved models, no local credentials or user database.  
**Testing environment:** Linux, Python 3.13 + scikit-learn 1.8.0, FastAPI, pytest, Node 22. Uploaded `node_modules` binaries target Windows; no external model/chat billing was used.

## Verified results

| Area | Check | Result |
|---|---|---|
| FastAPI routes | `/api/health`, `/api/config/options`, `/api/models/status`, `/api/history`, `/api/reports`, `/docs` through an actual running Uvicorn HTTP server | PASS: all HTTP 200 |
| Model training | Crop: Logistic Regression, KNN, Decision Tree, Random Forest on supplied data | PASS: trained, metrics evaluated, model saved and reloaded; Random Forest selected |
| Model training | Fertilizer: same four classifiers | PASS: trained, metrics evaluated, model saved and reloaded; Random Forest selected |
| Model training | Yield: Linear Regression, KNN, Decision Tree, Random Forest regression + 3-fold CV | PASS: trained, metrics evaluated, model saved and reloaded; Random Forest selected |
| Prediction | Valid sample rows for crop, fertilizer and yield | PASS: inference and SQLite history |
| Validation | Missing inputs, unsupported categories, `NaN`, infinities, boolean, invalid numeric input | PASS: 422 with useful message |
| Report | Build report from real prediction IDs; fetch it; create English PDF | PASS; PDF begins `%PDF`, rendered and visually inspected |
| AI chatbot | No key, empty text, English/Marathi/Hindi, conversation reuse, mocked success, fake 401/403/429/404/500, rate limit | PASS; mocked provider, no live billing |
| Administration | Unauthorized/wrong bearer key, nonexistent job, already queued retraining | PASS: 401, 404, 409 as appropriate |
| Model artifacts | Matching versioned metrics, saved model load, caching | PASS |
| Backend regression | `python -m pytest -q tests` | **36 passed** |
| Frontend offline source | JSX parsing, shared UI keys, hidden model scores, state reset, report fallback, chat request shape | **10 passed** via `npm run test:static` |
| Frontend UI/browser | Full Vite build, click-by-click Chrome flow and responsive visual QA | **NOT VERIFIED** — Windows-specific dependencies in uploaded copy; no Linux native Rollup/esbuild package or online npm install |
| AI external | Live Gemini/OpenAI provider request, account quota/credit balance, streaming response | **NOT VERIFIED** — avoided real user API calls and charges |
| Languages | English, Hindi, Marathi translation keys present, chatbot language passed to backend | PASS (source/tests); visual typography in browser unverified |
| PDF Marathi/Hindi | Server-side Devanagari PDF font absent | **NOT AVAILABLE** directly; browser Print-to-PDF fallback added, needs browser confirmation |
| Docker | Docker build, volume lifetime, internet deployment | **NOT VERIFIED** — Docker engine unavailable in audit runtime |

## Root causes and fixes

| Issue | Why it happened | Correction | How checked |
|---|---|---|---|
| Archived API key and admin token | `.env` files were inside the user-provided ZIP | Excluded all `.env` files from repaired archive; added backend/frontend `.dockerignore`; supplied placeholder `.env.example`. **Rotate previously shared credentials.** | ZIP content verified before delivery |
| Pickle / sklearn version warnings | Saved estimators were trained using scikit-learn **1.9.0**, while audit machine had 1.8.0 | Pinned `scikit-learn==1.9.0` in requirements; new Windows install should use that | Saved models load and predict on audit runtime with version warnings; exact pinned version must be verified locally |
| Repeated slow loading of models on status/options/prediction requests | Every request called `joblib.load` including a large fertilizer model | Added cache keyed by the version-specific artifact paths; cache naturally changes on retraining | Repeated backend tests; models still load and predict |
| Prediction might produce invalid or nonfinite values | Numeric validation accepted special floats and booleans as input candidates | Reject non-finite numbers and booleans, return HTTP 422; compute model prediction once | Negative API regression cases |
| Stale prediction visible after another submission or route switch | React state was not always reset when changing a form/feature | Clear old result on input updates and task/navigation changes; prefill only from crop-to-fertilizer navigation | JSX tests and source review; browser E2E remains to be run |
| Algorithm details leaked into farmer-facing output | Dashboard displayed the best model; prediction card and PDF also displayed the algorithm | Dashboard now displays Ready; prediction card and PDF no longer display model name; academic metrics remain available through API | Source checks and PDF checks |
| Multiple concurrent queued retrains | Duplicate-job detection only looked for `running` jobs, ignoring `queued` | Block new jobs if an active `queued` **or** `running` job exists | Automated admin regression test. Multi-process transaction-level locking not implemented |
| Mismatched model version/metadata on retraining | Stable `kind.json` and pointer could be updated at different moments | Version-specific metadata is loaded matching each model pointer; write pointer through atomic rename | Unit regression test with deliberately stale legacy metrics |
| Chatbot response gave only “AI unavailable” | Broad exception handler swallowed HTTP provider statuses | Return actionable, credential-safe errors for auth/permission, quota, model/URL mismatch, provider downtime, timeouts and invalid response | Mocked provider 401/403/429/404/500 and success tests |
| Whitespace-only chat was accepted | `min_length` alone accepts spaces | Trim and validate message before sending | HTTP 422 tests |
| Marathi/Hindi PDF download failed | Optional Devanagari TTF was missing; ReportLab lacks full shaping support without additional facilities | Website offers localized report preview and browser Print → Save as PDF fallback | Server-side failure verified; fallback JSX and CSS checked; browser rendering not yet verified |
| Print button printed entire site and JSON | `window.print()` executed without print-specific styling or human-readable report | Added formatted farm-report preview and print-only CSS | Static tests; needs end-to-end print QA in Chrome |
| Platform-specific `node_modules` not runnable on Linux | The ZIP contained Windows npm binaries but not Linux Rollup/esbuild optional dependencies | Excluded `node_modules` from portable archive; instructions to run `npm ci` on destination system | Native build blocker reproduced; no claim that actual Vite build has passed |

## Important limitations / not claimed as fixed

1. **No production user authentication:** history, predictions and reports are globally accessible to anyone who can reach the server. Do not expose port 8000 or deploy publicly without login, data ownership checks, HTTPS and proper CORS/security review.
2. **No real AI provider test:** Gemini/OpenAI still depends on a valid key, compatible endpoint/model, internet access and provider balance. Responses can be wrong.
3. **No browser-driven E2E test:** run `npm ci`, `npm test`, `npm run build` and interact with every page in Chrome/Edge on Windows. Native mobile and accessibility testing were not performed.
4. **Model generalizability:** extremely high crop performance may reflect the supplied dataset's patterns rather than reliable out-of-sample farm advice. This is not independently field-validated. Yield units are undocumented; outputs must not be labeled tonnes/hectare.
5. **Multilingual completeness:** the current translation dictionaries cover core interface labels, not every crop name or output message. Direct multilingual server-generated PDFs need a suitable Devanagari font.
6. **Retraining operations:** BackgroundTasks is an in-process development mechanism. The queued/running check helps locally but does not replace a durable job queue, transaction locking, migrations and crash recovery.
7. **Fertilizer best-model conflict:** the supplied current saved metrics and newly-run training select Random Forest, not Decision Tree. Update your research paper/PPT if they still describe Decision Tree as the winner without a matching earlier experiment.
8. **Existing local prediction history:** excluded `backend/agriculture.db` from the fixed ZIP. Back up and restore it manually if you need earlier predictions.

## Reproduce on Windows (PowerShell)

```powershell
# Terminal 1, inside the extracted smart-agriculture folder
Copy-Item .env.example .env
# Put NEW API credentials and a random ADMIN_TOKEN in .env if needed.
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
uvicorn app.main:app --reload --port 8000
```

```powershell
# Terminal 2, inside smart-agriculture/frontend
npm ci
npm run test:static
npm test
npm run build
npm run dev
```

Open `http://localhost:5173` and `http://localhost:8000/docs`. Verify the full form and chatbot UI manually; never send your API key to testers or screenshots. Use a separate provider-controlled test account if you must verify paid API quotas. If a user database is restored, do so only while the backend is stopped.
