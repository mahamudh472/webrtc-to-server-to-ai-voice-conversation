# Twilio WebRTC Setup Guide

## 🎯 Overview

This guide walks you through setting up Twilio WebRTC for browser-based voice calls with your AI assistant.

**Your Current Setup:**
- **Backend**: https://notifiable-jeni-unpalpablely.ngrok-free.dev
- **WebRTC Client**: https://notifiable-jeni-unpalpablely.ngrok-free.dev/webrtc-client.html
- **Server**: Running on localhost:8000

---

## 📋 Prerequisites

1. ✅ Twilio Account
2. ⚠️ Twilio API Key & Secret (need to create)
3. ⚠️ TwiML App (need to create)
4. ✅ ngrok tunnel running
5. ✅ FastAPI server running

---

## 🔧 Step-by-Step Setup

### Step 1: Create Twilio API Key

1. Go to: https://console.twilio.com/us1/develop/voice/manage/api-keys
2. Click **Create API Key**
3. Give it a name: "AI Voice Assistant"
4. Copy the **SID** (starts with SK...) and **Secret** (long random string)
5. **IMPORTANT**: Save the secret now - you can't see it again!

### Step 2: Create TwiML Application

1. Go to: https://console.twilio.com/us1/develop/voice/manage/twiml-apps
2. Click **Create new TwiML App**
3. Configure:
    - **Friendly Name**: AI Voice Assistant
    - **Voice - Request URL**: 
      ```
      https://notifiable-jeni-unpalpablely.ngrok-free.dev/api/webrtc/voice
      ```
    - **Voice - HTTP Method**: POST
    - **Status Callback URL**:
      ```
      https://notifiable-jeni-unpalpablely.ngrok-free.dev/api/webrtc/status
      ```
    - **Status Callback Method**: POST
4. Click **Save**
5. Copy the **Application SID** (starts with AP...)

### Step 3: Update .env File

Update your `.env` file with the new credentials:

```bash
TWILIO_ACCOUNT_SID=your_account_sid_here
TWILIO_AUTH_TOKEN=your_auth_token_here
TWILIO_API_KEY=SK...  # From Step 1
TWILIO_API_SECRET=...  # From Step 1
TWILIO_TWIML_APP_SID=AP...  # From Step 2
OPENAI_API_KEY=your_openai_api_key_here
SENDGRID_API_KEY=your_sendgrid_api_key_here
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/fastapi
JWT_SECRET=change_this_to_a_long_random_string
```

### Step 4: Restart FastAPI Server

```bash
# Stop current server (Ctrl+C)
cd /home/mahmud/Projects/fastapi_project
source env/bin/activate
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Step 5: Test the WebRTC Client

1. Open in browser: https://notifiable-jeni-unpalpablely.ngrok-free.dev/webrtc-client.html
2. Or open the local file: `frontend/public/webrtc-client.html`
3. Click **"Call AI Assistant"**
4. Start talking!

---

## 🧪 Testing & Debugging

### Test Token Generation

```bash
curl -X POST https://notifiable-jeni-unpalpablely.ngrok-free.dev/api/webrtc/token
```

Expected response:
```json
{
  "token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "identity": "user_abc123..."
}
```

### Check Server Logs

Your FastAPI server will show:
```
[WebSocket] Connected: CA...
[WebSocket] Stream started: {...}
[WebSocket] Stream stopped: {...}
```

### Monitor ngrok Traffic

Open: http://127.0.0.1:4040

You'll see all HTTP/WebSocket requests in real-time.

---

## 📊 Call Flow

```
Browser Client
     ↓
1. Request access token from /api/webrtc/token
     ↓
2. Initialize Twilio.Device with token
     ↓
3. Call device.connect()
     ↓
Twilio → Your Server
     ↓
4. Twilio calls /api/webrtc/voice webhook
     ↓
5. Server returns TwiML with <Stream>
     ↓
6. Twilio opens WebSocket to /ws/twilio/{call_sid}
     ↓
7. Audio streaming begins
     ↓
[Your AI Processing Here]
     ↓
8. Call ends → Save summary → Send notification
```

---

## 🔧 Implementation Status

### ✅ Completed
- FastAPI WebRTC endpoints
- Token generation API
- TwiML voice webhook
- WebSocket handler for audio streaming
- HTML/JS client for testing
- Status callbacks

### 🚧 To Implement

1. **OpenAI Realtime Integration** (`app/services/openai_realtime.py`)
    ```python
    # Connect to wss://api.openai.com/v1/realtime
    # Stream audio bidirectionally
    # Inject custom prompts
    ```

2. **Audio Codec Conversion**
    ```python
    # Twilio sends mulaw @ 8kHz
    # OpenAI expects PCM16 @ 24kHz or Opus
    # Need to decode/encode/resample
    ```

3. **Call Summary Generation**
    ```python
    # At call end, extract:
    # - Caller identity
    # - Intent/purpose
    # - Next actions
    # Save to CallSummary table
    ```

4. **Notifications**
    ```python
    # Send email via SendGrid
    # Send SMS via Twilio
    ```

---

## 🐛 Troubleshooting

### "Device is not ready"
- Check that token API returns valid JWT
- Verify TWILIO_API_KEY and TWILIO_API_SECRET in .env
- Check browser console for errors

### "Connection failed"
- Verify TwiML App webhook URL is correct
- Check that ngrok tunnel is running
- Ensure FastAPI server is accessible

### No audio
- Check microphone permissions in browser
- Verify WebSocket connection in /ws/twilio/{call_sid}
- Check server logs for audio frame events

### Token expired
- Tokens expire after 1 hour by default
- Refresh page to get new token
- Can increase TTL in token generation code

---

## 🔐 Security Checklist

- [ ] Never commit `.env` file
- [ ] Use Twilio request validation in production
- [ ] Implement rate limiting on token endpoint
- [ ] Add authentication to WebRTC client
- [ ] Use HTTPS only (no HTTP)
- [ ] Validate all incoming webhooks

---

## 📚 Resources

- [Twilio Client SDK Docs](https://www.twilio.com/docs/voice/sdks/javascript)
- [Twilio Media Streams](https://www.twilio.com/docs/voice/media-streams)
- [TwiML Reference](https://www.twilio.com/docs/voice/twiml)
- [OpenAI Realtime API](https://platform.openai.com/docs/guides/realtime)

---

## 🎉 Next Steps

Once you've completed the setup:

1. Test the client: Click "Call AI Assistant"
2. Implement OpenAI bridge in `app/services/openai_realtime.py`
3. Add audio processing logic
4. Test end-to-end with real voice interaction
5. Deploy to production (AWS/Heroku/DigitalOcean)

Happy coding! 🚀

