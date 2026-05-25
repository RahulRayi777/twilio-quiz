from fastapi import FastAPI, Form, Request
from fastapi.responses import JSONResponse, Response
from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse, Gather
from questions import QUESTIONS
from storage import init_storage, save_answer, save_recording, print_responses
from contextlib import asynccontextmanager
import os

# ── Config ──────────────────────────────────────────────────────

ACCOUNT_SID   = os.environ.get("ACCOUNT_SID")
AUTH_TOKEN    = os.environ.get("AUTH_TOKEN")
TWILIO_NUMBER = os.environ.get("TWILIO_NUMBER")
BASE_URL = "https://twilio-quiz-lwur.onrender.com"

client = Client(ACCOUNT_SID, AUTH_TOKEN)


# ── Startup ─────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_storage()
    yield

app = FastAPI(lifespan=lifespan)


# ── 1. Make Outbound Call ───────────────────────────────────────
@app.post("/make-call")
async def make_call(to: str = Form(...)):
    call = client.calls.create(
        to=to,
        from_=TWILIO_NUMBER,
        url=f"{BASE_URL}/welcome",
        record=True,
        recording_status_callback=f"{BASE_URL}/recording-callback",
        recording_status_callback_method="POST"
    )
    print(f"\n📞 Call initiated: {call.sid} → {to}")
    return JSONResponse({"call_sid": call.sid, "status": "initiated"})


# ── 2. Welcome ──────────────────────────────────────────────────
@app.post("/welcome")
async def welcome():
    response = VoiceResponse()
    response.say(
        "Hello! Welcome. We will now ask you a few Python questions. "
        "Please speak your answer clearly after each question.",
        voice="alice"
    )
    response.redirect(f"{BASE_URL}/ask?q=0", method="POST")
    return Response(content=str(response), media_type="text/xml")


# ── 3. Ask Question ─────────────────────────────────────────────
@app.post("/ask")
async def ask(q: int = 0):
    question = QUESTIONS[q]
    action_url = f"{BASE_URL}/answer?q={q}"

    response = VoiceResponse()
    gather = Gather(
        input="speech",
        action=action_url,
        method="POST",
        speech_timeout="auto",
        language="en-IN"
    )
    gather.say(question["text"], voice="alice")
    response.append(gather)

    # Fallback if no speech detected
    response.say("We did not catch that. Moving to next question.", voice="alice")
    response.redirect(action_url, method="POST")

    return Response(content=str(response), media_type="text/xml")


# ── 4. Save Answer + Next Question ─────────────────────────────
@app.post("/answer")
async def answer(
    q: int = 0,
    CallSid: str = Form(...),
    SpeechResult: str = Form(default="No answer captured")
):
    speech = SpeechResult.strip()
    question = QUESTIONS[q]

    # Save to CSV
    save_answer(CallSid, question["id"], question["text"], speech)
    print(f"  Q{q + 1} answer: {speech}")

    next_index = q + 1
    response = VoiceResponse()

    if next_index < len(QUESTIONS):
        response.say("Thank you.", voice="alice")
        response.redirect(f"{BASE_URL}/ask?q={next_index}", method="POST")
    else:
        response.say(
            "Thank you for your time. All your answers have been recorded. Goodbye!",
            voice="alice"
        )
        response.hangup()
        print_responses(CallSid)

    return Response(content=str(response), media_type="text/xml")


# ── 5. Recording Callback ───────────────────────────────────────
@app.post("/recording-callback")
async def recording_callback(
    RecordingSid: str = Form(...),
    RecordingUrl: str = Form(...),
    CallSid: str = Form(...),
    RecordingDuration: str = Form(default="0")
):
    print(f"\n🎙️  Recording ready — Duration: {RecordingDuration}s")
    save_recording(CallSid, RecordingSid, RecordingUrl, ACCOUNT_SID, AUTH_TOKEN)
    return Response(content="", status_code=200)


# ── Health Check ────────────────────────────────────────────────
@app.get("/")
async def index():
    return {"status": "Bot is running"}