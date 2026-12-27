# Smart Agriculture — single-server edition

## Windows
Install Python 3.11 (with the Python launcher) and Node.js LTS. Extract the ZIP into a writable folder. Double-click `START_WEBSITE.bat`. The first run downloads Python and Node dependencies and builds React; subsequent runs reuse dependencies. Keep the terminal open. The browser opens at http://127.0.0.1:8000. Stop with Ctrl+C. Alternatively run `py -3.11 start.py` from the project root. On Linux/macOS use `python3 start.py` with compatible Python and Node installed.

Create an account with a username (3–64 ASCII letters, digits, dots, underscores or hyphens) and password (8–128 characters). Sign in and sign out using the header. The session expires after seven days. The launcher creates a root `.env` with a random admin token if absent; use that token in the existing admin panel. Do not share it. Existing `.env` settings can be restored manually from a trusted backup. Rotate any previously exposed credentials.

## Data and compatibility
The original SQLite database, datasets, model artifacts, existing screens and prediction logic are preserved. Accounts gate access to the existing shared farm workspace; history and reports are not separated by user. Admin retraining still requires its separate token. This is a local academic application, not a public multi-tenant service. Do not expose the server publicly. HTTPS, rate limiting, user-specific data authorization and production deployment hardening would be required. The launcher binds to loopback only. Existing two-process development and Docker workflows remain available; the launcher is the recommended local workflow. API calls now require a login cookie except health and authentication routes.

## Verification
27 backend tests passed in an isolated SQLite database using the environment's scikit-learn 1.8.0 (project pins 1.9.0); model compatibility warnings occurred. Static frontend checks and JSX parsing passed. Full frontend build/browser and Windows launcher were not verified here because Node dependencies could not be downloaded. Run the launcher on Windows with internet access for the initial setup.
