import csv
import os
import requests
from datetime import datetime

CSV_FILE = "responses.csv"
RECORDINGS_FOLDER = "recordings"

def init_storage():
    if not os.path.exists(CSV_FILE):
        with open(CSV_FILE, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["call_sid", "question_id", "question", "answer", "timestamp"])
        print(f"Created {CSV_FILE}")

    os.makedirs(RECORDINGS_FOLDER, exist_ok=True)
    print(f"Recordings folder ready: {RECORDINGS_FOLDER}/")


def save_answer(call_sid, question_id, question, answer):
    with open(CSV_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            call_sid,
            question_id,
            question,
            answer,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ])
    print(f"  ✅ Answer saved to CSV")


def save_recording(call_sid, recording_sid, recording_url, account_sid, auth_token):
    audio_url = f"{recording_url}.mp3"
    response = requests.get(audio_url, auth=(account_sid, auth_token))

    filename = f"{RECORDINGS_FOLDER}/{call_sid}_{recording_sid}.mp3"
    with open(filename, "wb") as f:
        f.write(response.content)

    print(f"  ✅ Recording saved: {filename}")
    return filename


def print_responses(call_sid):
    with open(CSV_FILE, "r") as f:
        reader = csv.DictReader(f)
        rows = [r for r in reader if r["call_sid"] == call_sid]

    print(f"\n{'='*50}")
    print(f"  Responses for Call: {call_sid}")
    print(f"{'='*50}")
    for i, row in enumerate(rows):
        print(f"  Q{i+1}: {row['question']}")
        print(f"  A{i+1}: {row['answer']}")
        print(f"  Time: {row['timestamp']}")
        print("-" * 40)