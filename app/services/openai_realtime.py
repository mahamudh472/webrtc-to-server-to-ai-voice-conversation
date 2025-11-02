"""
OpenAI Realtime API Bridge for Twilio Media Streams
"""

import asyncio
import websockets
import json
import base64
import audioop
import time
from typing import Optional, Callable
from app.core.config import settings


class OpenAIRealtimeSession:
    """Manages a single OpenAI Realtime API session"""
    
    def __init__(
        self,
        call_sid: str,
        on_audio_callback: Optional[Callable] = None,
        on_transcript_callback: Optional[Callable] = None,
        on_error_callback: Optional[Callable] = None
    ):
        self.call_sid = call_sid
        self.on_audio_callback = on_audio_callback
        self.on_transcript_callback = on_transcript_callback
        self.on_error_callback = on_error_callback
        
        self.websocket: Optional[websockets.WebSocketClientProtocol] = None
        self.is_connected = False
        self.conversation_history = []
        self.audio_sent_count = 0
        self.audio_received_count = 0
        
        # Latency tracking
        self.speech_started_time = None
        self.speech_stopped_time = None
        self.response_started_time = None
        self.latencies = []
        
        # AI response state tracking
        self.ai_is_speaking = False
        
        # OpenAI Realtime API endpoint
        self.openai_url = "wss://api.openai.com/v1/realtime?model=gpt-4o-realtime-preview-2024-10-01"
        
    async def connect(self):
        """Connect to OpenAI Realtime API"""
        try:
            print(f"[OpenAI] Connecting to Realtime API...")
            print(f"[OpenAI] URL: {self.openai_url}")
            print(f"[OpenAI] API Key: {settings.OPENAI_API_KEY[:20]}..." if settings.OPENAI_API_KEY else "[OpenAI] NO API KEY!")
            
            headers = {
                "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                "OpenAI-Beta": "realtime=v1"
            }
            
            self.websocket = await websockets.connect(
                self.openai_url,
                extra_headers=headers,
                ping_interval=20,
                ping_timeout=20
            )
            
            self.is_connected = True
            print(f"[OpenAI] ✓ WebSocket connected successfully!")
            
            await self.configure_session()
            asyncio.create_task(self._listen_for_responses())
            
        except Exception as e:
            print(f"[OpenAI] ✗ Connection FAILED: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
            self.is_connected = False
            if self.on_error_callback:
                await self.on_error_callback(str(e))
    
    async def configure_session(self):
        """Configure the OpenAI session with low-latency settings"""
        config = {
            "type": "session.update",
            "session": {
                "turn_detection": {
                    "type": "server_vad",
                    "threshold": 0.7,  # Higher threshold = less sensitive to background noise
                    "prefix_padding_ms": 300,
                    "silence_duration_ms": 200,  # Slightly longer to avoid cutting off too quickly
                },
                "voice": "alloy",
                "instructions": "You are a helpful AI assistant. Give direct, brief answers. Keep responses under 2 sentences.",
                "input_audio_transcription": {
                    "model": "whisper-1"
                },
                "max_response_output_tokens": 100,  # Even shorter responses
                "temperature": 0.6  # Slightly faster generation
            }
        }
        await self.websocket.send(json.dumps(config))
        print("[OpenAI] ⚙️  Session configured for ultra-low latency")
    
    async def send_audio(self, audio_base64: str):
        """Send audio from Twilio to OpenAI"""
        if not self.is_connected or not self.websocket:
            return
        
        try:
            self.audio_sent_count += 1
            
            mulaw_data = base64.b64decode(audio_base64)
            pcm_8khz = audioop.ulaw2lin(mulaw_data, 2)
            pcm_24khz = audioop.ratecv(pcm_8khz, 2, 1, 8000, 24000, None)[0]
            pcm_base64 = base64.b64encode(pcm_24khz).decode('utf-8')
            
            message = {
                "type": "input_audio_buffer.append",
                "audio": pcm_base64
            }
            
            # Send immediately without waiting
            await self.websocket.send(json.dumps(message))
            
            if self.audio_sent_count == 1:
                print(f"[OpenAI] → Sent first audio chunk (optimized streaming)")
            elif self.audio_sent_count % 200 == 0:  # Reduced logging frequency
                print(f"[OpenAI] → Sent {self.audio_sent_count} audio chunks")
            
        except Exception as e:
            if self.audio_sent_count == 1:
                print(f"[OpenAI] ✗ Error sending audio: {e}")
    
    async def _listen_for_responses(self):
        """Listen for responses from OpenAI"""
        print(f"[OpenAI] Started listening for responses...")
        try:
            async for message in self.websocket:
                data = json.loads(message)
                event_type = data.get("type")
                
                # Only log important events, not every delta
                if event_type == "session.updated":
                    print(f"[OpenAI] ✓ Session configuration confirmed")
                
                elif event_type == "response.audio.delta":
                    self.audio_received_count += 1
                    
                    # Track response start time for latency calculation
                    if self.audio_received_count == 1 and self.speech_stopped_time:
                        self.ai_is_speaking = True
                        self.response_started_time = time.time()
                        latency_ms = (self.response_started_time - self.speech_stopped_time) * 1000
                        self.latencies.append(latency_ms)
                        
                        # Calculate statistics
                        avg_latency = sum(self.latencies) / len(self.latencies)
                        min_latency = min(self.latencies)
                        max_latency = max(self.latencies)
                        
                        print(f"[OpenAI] ← Received first AI audio!")
                        print(f"⚡ LATENCY: {latency_ms:.0f}ms (avg: {avg_latency:.0f}ms, min: {min_latency:.0f}ms, max: {max_latency:.0f}ms)")
                    
                    audio_base64 = data.get("delta", "")
                    await self._handle_ai_audio(audio_base64)
                    
                    if self.audio_received_count % 50 == 0:
                        print(f"[OpenAI] ← Received {self.audio_received_count} AI audio chunks")
                
                elif event_type == "response.audio_transcript.delta":
                    transcript = data.get("delta", "")
                    if self.on_transcript_callback:
                        await self.on_transcript_callback("assistant", transcript)
                
                elif event_type == "conversation.item.input_audio_transcription.completed":
                    transcript = data.get("transcript", "")
                    print(f"\n🗣️  [USER]: {transcript}\n")
                    self.conversation_history.append({"role": "user", "content": transcript})
                    if self.on_transcript_callback:
                        await self.on_transcript_callback("user", transcript)
                
                elif event_type == "input_audio_buffer.speech_started":
                    self.speech_started_time = time.time()
                    # Only cancel if AI is currently speaking
                    if self.ai_is_speaking:
                        print(f"[OpenAI] 🎤 User interrupted! Canceling AI response...")
                        try:
                            await self.websocket.send(json.dumps({
                                "type": "response.cancel"
                            }))
                            self.ai_is_speaking = False
                        except:
                            pass
                    else:
                        print(f"[OpenAI] 🎤 Speech detected (AI not speaking, no cancellation needed)")
                
                elif event_type == "input_audio_buffer.speech_stopped":
                    self.speech_stopped_time = time.time()
                    print(f"[OpenAI] 🔇 Speech ended")
                
                elif event_type == "response.audio_transcript.done":
                    # Full transcript available
                    transcript = data.get("transcript", "")
                    if transcript:
                        print(f"\n🤖 [AI SAID]: {transcript}\n")
                
                elif event_type == "response.done":
                    print(f"[OpenAI] ✓ Response completed")
                    self.ai_is_speaking = False
                
                elif event_type == "error":
                    error_data = data.get("error", {})
                    error_msg = error_data.get("message", "Unknown error")
                    print(f"[OpenAI] ✗ ERROR: {error_msg}")
                    print(f"[OpenAI] Error details: {error_data}")
                    if self.on_error_callback:
                        await self.on_error_callback(error_msg)
                
        except websockets.exceptions.ConnectionClosed as e:
            print(f"[OpenAI] Connection closed: {e}")
            self.is_connected = False
        except Exception as e:
            print(f"[OpenAI] ✗ Listen error: {type(e).__name__}: {e}")
            import traceback
            traceback.print_exc()
            self.is_connected = False
    
    async def _handle_ai_audio(self, pcm_base64: str):
        """Convert AI audio to Twilio format"""
        try:
            if not pcm_base64:
                return
                
            # Decode PCM audio from OpenAI
            pcm_24khz = base64.b64decode(pcm_base64)
            
            if len(pcm_24khz) == 0:
                return
            
            # Resample from 24kHz to 8kHz (Twilio requirement)
            pcm_8khz = audioop.ratecv(pcm_24khz, 2, 1, 24000, 8000, None)[0]
            
            # Convert linear PCM to mulaw
            mulaw_data = audioop.lin2ulaw(pcm_8khz, 2)
            
            # Base64 encode for Twilio
            mulaw_base64 = base64.b64encode(mulaw_data).decode('utf-8')
            
            if self.audio_received_count == 1:
                print(f"[Audio] First conversion: PCM24={len(pcm_24khz)}b → PCM8={len(pcm_8khz)}b → mulaw={len(mulaw_data)}b")
            
            # Send to Twilio via callback
            if self.on_audio_callback:
                await self.on_audio_callback(mulaw_base64)
                
        except Exception as e:
            print(f"[OpenAI] ✗ Error handling AI audio: {e}")
            import traceback
            traceback.print_exc()
    
    async def get_summary(self) -> dict:
        """Get conversation summary with latency stats"""
        print(f"[OpenAI] Total audio chunks sent: {self.audio_sent_count}")
        print(f"[OpenAI] Total AI audio received: {self.audio_received_count}")
        
        # Calculate latency statistics
        latency_stats = {}
        if self.latencies:
            latency_stats = {
                "average_ms": round(sum(self.latencies) / len(self.latencies), 1),
                "min_ms": round(min(self.latencies), 1),
                "max_ms": round(max(self.latencies), 1),
                "count": len(self.latencies)
            }
            print(f"⚡ Latency Stats: avg={latency_stats['average_ms']}ms, min={latency_stats['min_ms']}ms, max={latency_stats['max_ms']}ms")
        
        return {
            "summary": "Conversation completed",
            "action_items": [],
            "conversation_history": self.conversation_history,
            "audio_stats": {
                "sent": self.audio_sent_count,
                "received": self.audio_received_count
            },
            "latency_stats": latency_stats
        }
    
    async def close(self):
        """Close OpenAI connection"""
        self.is_connected = False
        if self.websocket:
            await self.websocket.close()
            print(f"[OpenAI] ✓ Connection closed")
