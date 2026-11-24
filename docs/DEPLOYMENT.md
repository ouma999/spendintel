# Deploying SpendIntel

SpendIntel ships as a Docker image, so it runs the same on any host that runs containers. Below is the simplest path (Render) and an AWS path.

## Before you deploy

1. Pick a long random API key, for example from `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`. Keep it private.
2. Make sure GitHub Actions shows green checks for **test** and **security** on `main`.

## Option A: Render (simplest, HTTPS included)

1. Sign in at render.com with your GitHub account.
2. **New → Web Service**, choose the `spendintel` repository.
3. Runtime: **Docker**. Render finds the `Dockerfile` automatically.
4. Environment variables:
   - `SPENDINTEL_API_KEY` = your key
   - `SPENDINTEL_DB` = `/app/data/spendintel.duckdb`
5. Add a **persistent disk** mounted at `/app/data` so loaded data survives restarts.
6. Create the service. Render gives you an `https://…onrender.com` address with HTTPS.
7. Open the address, load `data/sample_spend.csv` from the dashboard (enter your API key when asked), and check every section fills in.

## Option B: AWS Lightsail container service

1. Install Docker Desktop and the AWS CLI, and sign in with `aws configure`.
2. Build and push:
   ```bash
   docker build -t spendintel .
   aws lightsail create-container-service --service-name spendintel --power micro --scale 1
   aws lightsail push-container-image --service-name spendintel --label app --image spendintel
   ```
3. In the Lightsail console, create a deployment with the pushed image, port `8000`, and the environment variables above.
4. Lightsail gives you an HTTPS address. Note that Lightsail container storage is not persistent; for lasting data, attach a database or use Option A.

## After deploying

- Save dated screenshots of the live dashboard in `docs/screenshots/` and commit them.
- Add the live address to the README.
- Tick **Deploy to staging** in `docs/ROADMAP.md`.
