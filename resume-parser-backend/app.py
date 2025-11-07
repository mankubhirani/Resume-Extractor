from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import os
import mysql.connector
from parser import parse_resume
import pandas as pd

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ✅ Database connection
conn = mysql.connector.connect(
    host='localhost',
    user='root',
    password='root',
    database='resume_parser'
)
cursor = conn.cursor()

@app.route('/upload', methods=['POST'])
def upload():
    files = request.files.getlist('files')
    results = []

    for file in files:
        try:
            filepath = os.path.join(UPLOAD_FOLDER, file.filename)
            file.save(filepath)

            # ✅ Parse resume
            parsed = parse_resume(filepath)

            # ✅ Check for duplicate email
            cursor.execute("SELECT id FROM resumes WHERE email = %s", (parsed['email'],))
            if cursor.fetchone():
                parsed['status'] = "Skipped (Duplicate Email)"
                results.append(parsed)
                continue

            # ✅ Validate 10-digit phone number
            if parsed['phone'] != "Not Found":
                digits_only = ''.join(filter(str.isdigit, parsed['phone']))
                if len(digits_only) == 10:
                    parsed['phone'] = digits_only
                else:
                    parsed['phone'] = "Invalid"
            else:
                parsed['phone'] = "Invalid"

            # ✅ Insert data
            cursor.execute("""
                INSERT INTO resumes (name, email, phone, experience, skills, location)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (
                parsed['name'],
                parsed['email'],
                parsed['phone'],
                parsed['experience'],
                parsed['skills'],
                parsed['location']
            ))
            conn.commit()

            parsed['status'] = "Inserted"
            results.append(parsed)

        except Exception as e:
            results.append({
                "name": "Error",
                "email": "Error",
                "status": f"Failed: {str(e)}"
            })

        finally:
            # ✅ Remove file safely
            try:
                os.remove(filepath)
            except Exception as e:
                print(f"❌ File delete error: {e}")

    return jsonify(results)

@app.route('/data', methods=['GET'])
def get_data():
    cursor.execute("SELECT * FROM resumes")
    rows = cursor.fetchall()
    data = [
        {
            "id": r[0], "name": r[1], "email": r[2],
            "phone": r[3], "experience": r[4],
            "skills": r[5], "location": r[6]
        }
        for r in rows
    ]
    return jsonify(data)

@app.route('/export', methods=['GET'])
def export_excel():
    cursor.execute("SELECT name, email, phone, experience, skills, location FROM resumes")
    rows = cursor.fetchall()
    df = pd.DataFrame(rows, columns=["Name", "Email", "Phone", "Experience", "Skills", "Location"])
    file_path = "resume_data.xlsx"
    df.to_excel(file_path, index=False)
    return send_file(file_path, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True)
