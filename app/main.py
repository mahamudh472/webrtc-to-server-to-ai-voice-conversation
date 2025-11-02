import asyncio
import json
from fastapi import FastAPI, WebSocket, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, FileResponse
from fastapi.staticfiles import StaticFiles
from app.core.config import settings
from app.db.session import init_db
from app.api.routes import summaries, webrtc
import os

app = FastAPI(title="Realtime AI Voice Assistant MVP - WebRTC Edition")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def on_startup():
    # Initialize DB (create tables) — replace with Alembic migrations for prod
    await init_db()


# Include API routers
app.include_router(summaries.router, prefix="/api/summaries", tags=["summaries"])
app.include_router(webrtc.router, prefix="/api/webrtc", tags=["webrtc"])


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/webrtc-client.html")
async def serve_webrtc_client():
    """Serve the WebRTC client HTML file"""
    html_path = os.path.join(os.path.dirname(__file__), "..", "frontend", "public", "webrtc-client.html")
    return FileResponse(html_path)


@app.get("/twilio.min.js")
async def serve_twilio_sdk():
    """Serve the Twilio SDK JavaScript file"""
    js_path = os.path.join(os.path.dirname(__file__), "..", "frontend", "public", "twilio.min.js")
    return FileResponse(js_path, media_type="application/javascript")


@app.websocket("/ws/twilio/{call_sid}")
async def twilio_ws(websocket: WebSocket, call_sid: str):
    """
    WebSocket endpoint for Twilio Media Streams (WebRTC voice).
    
    This endpoint receives:
    - 'start': Stream metadata when call starts
    - 'media': Audio frames (mulaw, 8kHz, base64 encoded)
    - 'stop': When stream ends
    """
    from app.services.openai_realtime import OpenAIRealtimeSession
    from app.models.call import CallSummary
    from app.db.session import get_session
    import uuid
    
    await websocket.accept()
    print(f"\n{'='*60}")
    print(f"[WebSocket] ✓ Connected: {call_sid}")
    print(f"{'='*60}\n")
    
    openai_session = None
    stream_sid = None
    audio_count = 0
    audio_sent_to_twilio = 0
    
    # Callback to send AI audio to Twilio
    async def send_audio_to_twilio(audio_base64: str):
        """Send audio from OpenAI back to Twilio"""
        nonlocal audio_sent_to_twilio
        try:
            if not stream_sid:
                return
                
            audio_sent_to_twilio += 1
            
            # Twilio Media Stream format for outbound audio
            message = {
                "event": "media",
                "streamSid": stream_sid,
                "media": {
                    "track": "outbound",
                    "chunk": str(audio_sent_to_twilio),
                    "timestamp": str(audio_sent_to_twilio * 20),  # 20ms per chunk
                    "payload": audio_base64
                }
            }
            
            # Send immediately without logging overhead
            await websocket.send_json(message)
            
            # Minimal logging to reduce latency
            if audio_sent_to_twilio == 1:
                print(f"[Twilio] ← AI audio streaming started")
            elif audio_sent_to_twilio % 100 == 0:  # Reduced frequency
                print(f"[Twilio] ← {audio_sent_to_twilio} chunks")
                
        except Exception as e:
            print(f"[Twilio] ✗ Error sending audio: {e}")
    
    # Callback for transcripts
    async def handle_transcript(role: str, text: str):
        """Log transcript from user or assistant"""
        emoji = "🗣️" if role == "user" else "🤖"
        print(f"\n{emoji} [{role.upper()}]: {text}\n")
    
    # Callback for errors
    async def handle_error(error: str):
        """Log OpenAI errors"""
        print(f"[OpenAI] ✗ ERROR: {error}")
    
    try:
        while True:
            message = await websocket.receive_text()
            data = json.loads(message) if message.startswith('{') else {}
            
            event = data.get("event")
            
            if event == "start":
                stream_sid = data.get("streamSid")
                print(f"[Twilio] ✓ Media stream started")
                print(f"[Twilio] Stream SID: {stream_sid}")
                print(f"[Twilio] Track: {data.get('start', {}).get('tracks', 'unknown')}")
                
                # Initialize OpenAI Realtime connection
                print(f"\n[OpenAI] Initializing connection...")
                openai_session = OpenAIRealtimeSession(
                    call_sid=call_sid,
                    on_audio_callback=send_audio_to_twilio,
                    on_transcript_callback=handle_transcript,
                    on_error_callback=handle_error
                )
                
                print(f"[OpenAI] Connecting to Realtime API...")
                await openai_session.connect()
                
                if openai_session.is_connected:
                    print(f"[OpenAI] ✓ Successfully connected!")
                else:
                    print(f"[OpenAI] ✗ Failed to connect!")
                
            elif event == "media":
                # Audio frame from caller
                audio_count += 1
                
                if audio_count % 100 == 0:  # Log every 100 frames to avoid spam
                    print(f"[Twilio] → Received {audio_count} audio frames from caller")
                
                if openai_session:
                    if openai_session.is_connected:
                        media = data.get("media", {})
                        audio_payload = media.get("payload", "")
                        
                        # Forward to OpenAI
                        await openai_session.send_audio(audio_payload)
                        
                        if audio_count == 1:
                            print(f"[OpenAI] → Sent first audio frame to OpenAI (payload length: {len(audio_payload)})")
                    else:
                        if audio_count == 1:
                            print(f"[OpenAI] ✗ Not connected - cannot send audio!")
                else:
                    if audio_count == 1:
                        print(f"[OpenAI] ✗ Session not initialized!")
                
            elif event == "stop":
                print(f"\n[Twilio] Stream stopped (received {audio_count} total audio frames)")
                
                # Get conversation summary from OpenAI
                if openai_session:
                    print(f"[OpenAI] Requesting conversation summary...")
                    summary_data = await openai_session.get_summary()
                    print(f"[OpenAI] Summary: {summary_data.get('summary', 'N/A')}")
                    
                    # Save to database
                    try:
                        async with get_session() as session:
                            call_summary = CallSummary(
                                id=uuid.uuid4(),
                                call_sid=call_sid,
                                summary=summary_data,
                                next_actions=summary_data.get("action_items", [])
                            )
                            session.add(call_summary)
                            await session.commit()
                            print(f"[Database] ✓ Saved summary for call {call_sid}")
                    except Exception as e:
                        print(f"[Database] ✗ Error saving summary: {e}")
                    
                    # Close OpenAI connection
                    await openai_session.close()
                
                break
                
    except Exception as e:
        print(f"[WebSocket] ✗ EXCEPTION: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if openai_session:
            await openai_session.close()
        await websocket.close()
        print(f"\n[WebSocket] ✓ Disconnected: {call_sid}\n")
