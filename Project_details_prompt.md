You are an expert FastAPI developer. I want you to generate a full project scaffold for a **privacy-first real-time AI voice assistant MVP**. The project requirements are:

1. **Realtime Voice Call Handling**
   - Use **Twilio Realtime Voice** to answer inbound phone calls.
   - Full-duplex audio: both AI and caller speak simultaneously.
   - Real-time streaming between Twilio and GPT-4o Realtime API.
   - Ensure **end-to-end latency under 500 ms** using WebSocket multiplexing and a small jitter buffer (~50–100 ms).

2. **GPT-4o Realtime AI Assistant**
   - Stream caller audio to GPT-4o Realtime API.
   - Inject **custom context or prompts** per call for business-specific responses.
   - Stream GPT-generated speech back to the caller in real-time.
   - No audio or raw transcripts are stored—only structured JSON summaries.

3. **Caller Intent & Summary**
   - Extract key info: caller name, phone number, intent/reason, next actions.
   - Generate **structured JSON summary** after each call.
   - Send summary via **email (SendGrid)** or **SMS (Twilio)**.

4. **FastAPI Backend**
   - Handles Twilio webhook and streaming server.
   - Stores **call metadata and structured summaries** in PostgreSQL (AWS RDS or local).
   - Use **async endpoints** wherever possible to maintain low latency.
   - Include **JWT auth** for admin/dashboard access.

5. **Dashboard (React.js)**
   - Minimal MVP view: table or JSON viewer showing call summaries.
   - Secure login.
   - Optional later: UI polish with charts/filters.

6. **Deployment**
   - Dockerize backend for local development and AWS EC2 deployment.
   - Environment variables for Twilio, OpenAI API keys, SendGrid, PostgreSQL credentials.
   - Include **README and architecture guide**.

7. **Development Steps**
   - Step 1: Set up FastAPI project scaffold with async WebSocket support.
   - Step 2: Integrate Twilio Realtime Voice webhook and receive audio frames.
   - Step 3: Stream audio frames to GPT-4o Realtime API with custom prompt injection.
   - Step 4: Capture GPT response frames, stream back to Twilio, and generate structured JSON.
   - Step 5: Store summaries in PostgreSQL and send notifications (email/SMS).
   - Step 6: Minimal React.js dashboard to view summaries.
   - Step 7: Dockerize and deploy.

8. **Comments for Setup**
   - Highlight **where to insert Twilio account SID and auth token**.
   - Highlight **where to insert OpenAI API key**.
   - Highlight **where to configure SendGrid and PostgreSQL connection**.
   - Mark areas where **custom prompts per client** should be inserted for AI responses.

Please generate:
- FastAPI backend scaffold with async WebSocket support.
- Twilio <> OpenAI Realtime streaming logic.
- PostgreSQL models for storing call summaries.
- Basic endpoint for React.js dashboard to fetch summaries.
- Clear comments showing where user-specific environment/setup is needed.
- Include notes on latency optimization (chunked audio, jitter buffer, async streaming).
- Use **best practices for code structure, modularity, and async handling**.

