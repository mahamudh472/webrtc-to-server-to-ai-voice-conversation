# Privacy-first Real-time AI Voice Assistant (MVP)

This repository contains a scaffold for a privacy-first real-time AI voice assistant using FastAPI, Twilio Realtime Voice, and GPT-4o Realtime API.

Key features in the scaffold:
- FastAPI async backend with WebSocket support
- Places to integrate Twilio Realtime Voice inbound call handling
- Streaming bridge to OpenAI GPT-4o Realtime (placeholder service)
- PostgreSQL storage for structured JSON call summaries
- Send summary notifications via SendGrid (email) or Twilio (SMS)
- Minimal React dashboard to view call summaries
- Dockerfile and docker-compose for local development

Environment variables (see `.env.example`):
- TWILIO_ACCOUNT_SID (Twilio account SID)
- TWILIO_AUTH_TOKEN (Twilio auth token)
- OPENAI_API_KEY (OpenAI / GPT-4o Realtime API key)
- SENDGRID_API_KEY (SendGrid API key)
- DATABASE_URL (SQLAlchemy async URL for Postgres)
- JWT_SECRET (secret for admin JWT tokens)

Important: This scaffold intentionally does NOT persist raw audio or transcripts. Only structured JSON summaries are stored.

Where to insert credentials / custom prompts:
- `app/core/config.py`: environment loading and secrets
- `app/services/openai_realtime.py`: where to connect and stream to GPT-4o Realtime
- `app/services/twilio_handler.py`: Twilio integration and per-call prompt injection
- `app/services/notifications.py`: SendGrid and Twilio SMS hooks

Latency notes and suggestions (see docs in code):
- Use small audio chunks (20–80 ms frames) and a jitter buffer (~50–100 ms).
- Use WebSocket multiplexing to avoid opening many TCP connections.
- Keep CPU-bound work off the main event loop (use background tasks or workers).

How to run locally (example):
1. Copy `.env.example` to `.env` and fill values.
2. Start local Postgres + backend via Docker Compose:

```bash
docker-compose up --build
```

3. Open http://localhost:8000/docs for API docs.

Next steps:
- Implement concrete OpenAI realtime WebSocket logic in `app/services/openai_realtime.py`.
- Wire Twilio Realtime Voice to the `/ws/twilio` endpoint (see comments).
- Build out the React dashboard with authentication.
