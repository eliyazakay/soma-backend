import os
import json
from flask import Flask, request, jsonify
from flask_cors import CORS
from supabase import create_client, Client
from groq import Groq
from dotenv import load_dotenv

# טעינת הגדרות
load_dotenv()

# מילון תמונות קבוע ומדויק - המפתח חייב להתאים לשם שה-AI מחזיר
EXERCISE_IMAGES = {
    "Cobra Stretch": "https://images.unsplash.com/photo-1544367567-0f2fcb009e0b?q=80&w=400",
    "Child's Pose": "https://images.unsplash.com/photo-1510894347713-fc3ed6fdf539?q=80&w=400",
    "Downward-Facing Dog": "https://images.unsplash.com/photo-1506126613408-eca07ce68773?q=80&w=400",
    "Seated Forward Fold": "https://images.unsplash.com/photo-1518310352947-78ff9c3d0998?q=80&w=400",
    "Hamstring Stretch": "https://images.unsplash.com/photo-1599447421416-3414500d18a5?q=80&w=400"
}

app = Flask(__name__)
CORS(app)

# אתחול שירותים
supabase: Client = create_client(os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_KEY"))
groq_client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

@app.route('/api/recovery', methods=['POST'])
def recovery():
    try:
        request_body = request.json
        workout_type = request_body.get("activity_type", "general stretching")
        intensity = request_body.get("intensity", 5)
        user_id = request_body.get("user_id", "default_user")

        # יצירת רשימת השמות המותרים כדי להנחות את ה-AI
        allowed_names = ", ".join(EXERCISE_IMAGES.keys())

        # עדכון הפרומפט: מבקשים מה-AI להשתמש רק בשמות מהרשימה שלנו
        prompt = f"""
        Generate a JSON array of 3 recovery stretches for a {workout_type}.
        CHOOSE ONLY from these exact names: {allowed_names}.
        For each stretch, include 'name' and 'duration_seconds'.
        Return ONLY the raw JSON array.
        """

        response = groq_client.chat.completions.create(
            messages=[
                {"role": "system", "content": "You are a helpful fitness AI. Always return raw JSON arrays without markdown wrappers."},
                {"role": "user", "content": prompt}
            ],
            model="llama-3.3-70b-versatile",
        )
        
        ai_plan_text = response.choices[0].message.content.strip()
        
        if ai_plan_text.startswith("```"):
            ai_plan_text = ai_plan_text.split("```")[1]
            if ai_plan_text.startswith("json"):
                ai_plan_text = ai_plan_text[4:]
        
        ai_plan_json = json.loads(ai_plan_text)

        # לוגיקת הצמדת התמונות (Mapping)
        # לוגיקת הצמדת התמונות המשופרת (Fuzzy Matching)
        for exercise in ai_plan_json:
            name_from_ai = exercise.get('name', '').lower()
            # הגדרת תמונת ברירת מחדל איכותית
            exercise['image_url'] = "https://images.unsplash.com/photo-1552196564-97c11f78235e?q=80&w=400"
            
            # מעבר על המילון ובדיקה אם מפתח (כמו 'cobra') קיים בתוך השם שה-AI נתן
            for key, url in EXERCISE_IMAGES.items():
                if key.lower() in name_from_ai:
                    exercise['image_url'] = url
                    break # מצאנו התאמה, אפשר להמשיך לתרגיל הבא

        try:
            supabase.table("recovery_sessions").insert({
                "user_id": user_id,
                "ai_generated_plan": ai_plan_json,
                "status": "pending"
            }).execute()
        except Exception as db_e:
            print(f"Database save skipped or failed: {db_e}")

        return jsonify({
            "success": True, 
            "data": [{"ai_generated_plan": ai_plan_json}]
        })

    except Exception as e:
        print(f"Error: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

if __name__ == '__main__':
    # Render מגדיר פורט באופן אוטומטי, אנחנו צריכים לקרוא אותו
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)