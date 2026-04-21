# Anchor — RUNBOOK

## Local Development Setup

### Prerequisites
- Docker & Docker Compose
- Node.js 20+ (for frontend dev outside Docker)
- Python 3.11+ (for backend dev outside Docker)

### Quick Start
```bash
# 1. Copy env file and add your keys
cp .env.example .env
# Edit .env with your actual API keys

# 2. Start all services
docker compose up

# 3. Open the app
# Frontend:   http://localhost:3000
# API Docs:   http://localhost:8000/docs
# Health:     http://localhost:8000/health
```

### Running Without Docker
```bash
# Backend
cd api
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Frontend
cd web
npm install
npm run dev

# Worker (requires Redis running)
cd api
celery -A worker.celery_app:celery worker --loglevel=info

# Beat (scheduler)
cd api
celery -A worker.celery_app:celery beat --loglevel=info
```

### Seed Demo Data
```bash
cd api
python ../scripts/seed.py
# Login with: demo@anchor.dev
```

---

## OAuth App Setup Guide

### GitHub OAuth App
1. Go to https://github.com/settings/developers
2. Click "New OAuth App"
3. Settings:
   - Application name: `Anchor`
   - Homepage URL: `http://localhost:3000`
   - Authorization callback URL: `http://localhost:8000/integrations/github/callback`
4. Copy Client ID and Client Secret to `.env`

### Google OAuth (Calendar + Gmail + Drive)
1. Go to https://console.cloud.google.com/
2. Create a new project called "Anchor"
3. Enable APIs: Google Calendar API, Gmail API, Google Drive API
4. Go to Credentials → Create OAuth 2.0 Client ID
5. Application type: Web application
6. Authorized redirect URIs: `http://localhost:8000/integrations/google/callback`
7. Copy Client ID and Client Secret to `.env`

### Slack App
1. Go to https://api.slack.com/apps → Create New App
2. Choose "From scratch", name it "Anchor"
3. Under OAuth & Permissions, add redirect URL: `http://localhost:8000/integrations/slack/callback`
4. Add Bot Token Scopes: `chat:write`, `channels:read`, `im:read`, `im:write`
5. Under Event Subscriptions, enable and set Request URL: `https://your-domain.com/webhooks/slack`
6. Copy Client ID, Client Secret, and Signing Secret to `.env`

### Notion Integration
1. Go to https://www.notion.so/my-integrations → Create new integration
2. Name: "Anchor"
3. Type: Public integration (for OAuth flow)
4. Redirect URI: `http://localhost:8000/integrations/notion/callback`
5. Copy OAuth client ID and secret to `.env`

### Jira OAuth (Atlassian)
1. Go to https://developer.atlassian.com/console/myapps/
2. Create a new OAuth 2.0 (3LO) app
3. Add callback URL: `http://localhost:8000/integrations/jira/callback`
4. Required scopes: `read:jira-work`, `write:jira-work`
5. Copy Client ID and Client Secret to `.env`

### Telegram Bot
1. Open Telegram, message @BotFather
2. Send `/newbot`, follow prompts
3. Copy the bot token to `TELEGRAM_BOT_TOKEN` in `.env`
4. Set webhook: `https://your-domain.com/webhooks/telegram`

### Twilio (WhatsApp)
1. Go to https://www.twilio.com/console
2. Get Account SID and Auth Token from dashboard
3. Set up WhatsApp Sandbox: https://www.twilio.com/console/sms/whatsapp/sandbox
4. Copy SID, token, and sandbox number to `.env`

### Resend (Email)
1. Go to https://resend.com/
2. Create an account and get an API key
3. Add your domain (or use their sandbox for testing)
4. Copy API key to `RESEND_API_KEY` in `.env`

---

## Database Migrations

```bash
# Generate a new migration after model changes
cd api
alembic revision --autogenerate -m "description of changes"

# Apply migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1
```

## Deployment

### Frontend (Vercel)
- Connect your repo to Vercel
- Set root directory to `web/`
- Add environment variables from `.env`

### Backend (Railway)
- Create three services from the same repo:
  1. API: start command `uvicorn main:app --host 0.0.0.0 --port $PORT`
  2. Worker: start command `celery -A worker.celery_app:celery worker --loglevel=info`
  3. Beat: start command `celery -A worker.celery_app:celery beat --loglevel=info`
- All share the same env vars
- Point to your Postgres (Supabase/Neon) and Redis (Upstash) URLs
