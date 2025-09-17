# Affiliate WhatsApp Bot (Demo)

This project is a ready-to-run **FastAPI** app that shows a configurable interface to:
- configure affiliate API keys / scraping preferences
- configure Twilio (WhatsApp) credentials for sending messages
- run a scheduler that fetches promotions (demo/mock fetch) and stores them in SQLite
- view offers in a dashboard and send them manually or automatically to a WhatsApp number/group

IMPORTANT: This is a complete **self-hostable** project. I cannot host it for you, so you'll need to run it locally or deploy it to a cloud provider (Railway, Render, Fly, Heroku, DigitalOcean App Platform, etc.).

## Quick start (local)

1. Unzip the project
2. Create a virtualenv and install dependencies:
   ```bash
   python -m venv venv
   source venv/bin/activate   # on Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Run the app:
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000
   ```
4. Open http://localhost:8000 in your browser

## How to obtain a public URL (fast options)
- **Railway.app**: push this repo and deploy, it gives a public URL.
- **Render.com**: free web services for small apps.
- **Fly.io** or **DigitalOcean App Platform** also work.
- If you want, follow provider docs to deploy the Dockerfile included.

## WhatsApp sending (Twilio)
- Register an account at Twilio, enable the WhatsApp sandbox or request WhatsApp Business API access.
- Put your `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN` and `TWILIO_WHATSAPP_FROM` (e.g. "whatsapp:+1415...") in the app config page.
- Put the target group or number in `send_to` field (format: whatsapp:+55XXXXXXXXX).

## Affiliate connectors
- Connectors are implemented as **stubs** / examples in `connectors.py`. For production you should replace them with real API calls to Shopee, Mercado Livre, Amazon or your affiliate provider, using their SDKs or APIs. Each connector returns offers with the same schema so the rest of the app works unchanged.

## Files included
- `main.py` - FastAPI app + scheduler
- `connectors.py` - example connector functions (mock)
- `templates/` - Jinja2 templates (UI)
- `static/` - static assets (minimal)
- `Dockerfile` - build container
- `requirements.txt` - dependencies

## Security / production notes
- Do not store API keys in plaintext in production; use environment variables or a secret manager.
- Respect affiliate program policies and WhatsApp policies (no spam).
- Limit message frequency and test thoroughly.

If you want, I can help you deploy this to Railway/Render step-by-step — but I cannot directly create a public URL from here.    
