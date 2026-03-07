import urllib.request
import json

url = "http://localhost:3000"

# הנתונים שאנחנו שולחים לשרת (כאילו האפליקציה שלחה אותם)
data = {
    "user_id": "0c2a7acc-fa46-4514-a20a-0b22ac9058fc",
    "workout_id": "c7ae08bb-6bb5-49cd-83af-e8374e60e887",
    "workout_type": "Running",
    "intensity_level": 8
}

req = urllib.request.Request(url, method="POST")
req.add_header('Content-Type', 'application/json')
data_bytes = json.dumps(data).encode('utf-8')

print("Sending workout data to Soma Backend...")

try:
    with urllib.request.urlopen(req, data=data_bytes) as response:
        result = json.loads(response.read().decode('utf-8'))
        print("✅ Success! The AI created a plan and saved it to Supabase:")
        print(json.dumps(result, indent=2, ensure_ascii=False))
except urllib.error.HTTPError as e:
    print("❌ Error from Server:", e.read().decode('utf-8'))
except Exception as e:
    print("❌ Error:", e)