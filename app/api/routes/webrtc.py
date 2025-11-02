from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response
from twilio.jwt.access_token import AccessToken
from twilio.jwt.access_token.grants import VoiceGrant
from app.core.config import settings
import secrets

router = APIRouter()


@router.post("/token")
async def get_webrtc_token(request: Request):
    """
    Generate Twilio access token for WebRTC client.
    
    This token allows a browser to make/receive calls using Twilio Client SDK.
    """
    try:
        # Validate required settings
        if not settings.TWILIO_ACCOUNT_SID:
            raise HTTPException(status_code=500, detail="TWILIO_ACCOUNT_SID not configured")
        if not settings.TWILIO_API_KEY:
            raise HTTPException(status_code=500, detail="TWILIO_API_KEY not configured")
        if not settings.TWILIO_API_SECRET:
            raise HTTPException(status_code=500, detail="TWILIO_API_SECRET not configured")
        if not settings.TWILIO_TWIML_APP_SID:
            raise HTTPException(status_code=500, detail="TWILIO_TWIML_APP_SID not configured")
        
        # Generate unique identity for this user session
        identity = f"user_{secrets.token_hex(8)}"
        
        # Create access token with 1 hour validity
        token = AccessToken(
            settings.TWILIO_ACCOUNT_SID,
            settings.TWILIO_API_KEY,
            settings.TWILIO_API_SECRET,
            identity=identity,
            ttl=3600  # Token valid for 1 hour
        )
        
        # Create Voice grant
        voice_grant = VoiceGrant(
            outgoing_application_sid=settings.TWILIO_TWIML_APP_SID,
            incoming_allow=True
        )
        
        token.add_grant(voice_grant)
        
        jwt_token = token.to_jwt()
        
        print(f"Generated token for identity: {identity}")
        
        return {
            "token": jwt_token,
            "identity": identity
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Token generation error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Token generation failed: {str(e)}")


@router.post("/voice")
async def handle_voice_call(request: Request):
    """
    TwiML webhook for incoming/outgoing WebRTC calls.
    
    Compatible with Twilio Trial accounts - no external phone numbers needed.
    """
    from twilio.twiml.voice_response import VoiceResponse, Connect, Stream
    
    form_data = await request.form()
    call_sid = form_data.get("CallSid", "unknown")
    from_number = form_data.get("From", "")
    to_number = form_data.get("To", "")
    
    print(f"[Voice Webhook] Call: {call_sid} | From: {from_number} | To: {to_number}")
    
    response = VoiceResponse()
    
    # Greet the caller
    response.say("Connecting you to your AI assistant.", voice="Polly.Joanna")
    
    # Get the host header - use X-Forwarded-Host if behind proxy (like ngrok)
    host = request.headers.get('x-forwarded-host') or request.headers.get('host')
    ws_url = f"wss://{host}/ws/twilio/{call_sid}"
    
    print(f"[Voice Webhook] WebSocket URL: {ws_url}")
    
    # Use Connect with Stream for bidirectional audio
    connect = Connect()
    stream = Stream(url=ws_url)
    connect.append(stream)
    response.append(connect)
    
    twiml_xml = response.to_xml()
    print(f"[Voice Webhook] TwiML response generated for {call_sid}")
    print(f"[Voice Webhook] TwiML:\n{twiml_xml}\n")
    
    return Response(content=twiml_xml, media_type="application/xml")


@router.post("/status")
async def call_status_callback(request: Request):
    """
    Callback for call status updates (ringing, answered, completed, etc.)
    """
    form_data = await request.form()
    call_sid = form_data.get("CallSid")
    call_status = form_data.get("CallStatus")
    call_duration = form_data.get("CallDuration", "0")
    
    print(f"Call {call_sid} status: {call_status}, duration: {call_duration}s")
    
    # TODO: Update database with call status
    # TODO: If completed, trigger summary generation and notifications
    
    return {"status": "received"}

