from flask import Flask, render_template, request, redirect
import sqlite3
from datetime import datetime
import re
import requests

app = Flask(__name__)

# --------------------
# Database Creation
# --------------------
def init_db():
    conn = sqlite3.connect('database.db')

    conn.execute('''
    CREATE TABLE IF NOT EXISTS patients(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        fullname TEXT,
        dob TEXT,
        email TEXT,
        glucose REAL,
        haemoglobin REAL,
        cholesterol REAL,
        remarks TEXT
    )
    ''')

    conn.commit()
    conn.close()


init_db()

# --------------------
# Static AI Prediction (Fallback)
# --------------------
def predict_health(glucose, haemoglobin, cholesterol):

    if glucose > 140:
        return "High Diabetes Risk"

    elif cholesterol > 200:
        return "High Cholesterol Risk"

    elif haemoglobin < 12:
        return "Possible Anaemia"

    else:
        return "Healthy"


# --------------------
# OpenRouter AI Prediction
# --------------------
def get_ai_remark(glucose, haemoglobin, cholesterol):

    api_key = "YOUR_NEW_API_KEY"

    prompt = f"""
    Patient Blood Test Results:

    Glucose: {glucose}
    Haemoglobin: {haemoglobin}
    Cholesterol: {cholesterol}

    Give a short health risk assessment in one sentence.
    """

    try:

        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": "mistralai/mistral-7b-instruct",
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            },
            timeout=15
        )

        response.raise_for_status()

        data = response.json()

        return data["choices"][0]["message"]["content"]

    except Exception:
        return predict_health(
            glucose,
            haemoglobin,
            cholesterol
        )


# --------------------
# Home Page
# --------------------
@app.route('/')
def index():

    conn = sqlite3.connect('database.db')

    patients = conn.execute(
        "SELECT * FROM patients"
    ).fetchall()

    conn.close()

    return render_template(
        'index.html',
        patients=patients
    )


# --------------------
# Add Patient
# --------------------
@app.route('/add', methods=['GET', 'POST'])
def add():

    if request.method == 'POST':

        fullname = request.form['fullname']
        dob = request.form['dob']
        email = request.form['email']

        email_pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'

        if not re.match(email_pattern, email):
            return "Invalid Email Address"

        dob_date = datetime.strptime(
            dob,
            "%Y-%m-%d"
        )

        if dob_date > datetime.now():
            return "Date of Birth cannot be in the future"

        glucose = float(
            request.form['glucose']
        )

        haemoglobin = float(
            request.form['haemoglobin']
        )

        cholesterol = float(
            request.form['cholesterol']
        )

        remarks = get_ai_remark(
            glucose,
            haemoglobin,
            cholesterol
        )

        conn = sqlite3.connect('database.db')

        conn.execute(
            '''
            INSERT INTO patients
            (
                fullname,
                dob,
                email,
                glucose,
                haemoglobin,
                cholesterol,
                remarks
            )
            VALUES (?,?,?,?,?,?,?)
            ''',
            (
                fullname,
                dob,
                email,
                glucose,
                haemoglobin,
                cholesterol,
                remarks
            )
        )

        conn.commit()
        conn.close()

        return redirect('/')

    return render_template('add.html')


# --------------------
# Delete Patient
# --------------------
@app.route('/delete/<int:id>')
def delete(id):

    conn = sqlite3.connect('database.db')

    conn.execute(
        "DELETE FROM patients WHERE id=?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect('/')


# --------------------
# Edit Patient
# --------------------
@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit(id):

    conn = sqlite3.connect('database.db')

    if request.method == 'POST':

        fullname = request.form['fullname']
        dob = request.form['dob']
        email = request.form['email']

        glucose = float(
            request.form['glucose']
        )

        haemoglobin = float(
            request.form['haemoglobin']
        )

        cholesterol = float(
            request.form['cholesterol']
        )

        remarks = get_ai_remark(
            glucose,
            haemoglobin,
            cholesterol
        )

        conn.execute(
            '''
            UPDATE patients
            SET
                fullname=?,
                dob=?,
                email=?,
                glucose=?,
                haemoglobin=?,
                cholesterol=?,
                remarks=?
            WHERE id=?
            ''',
            (
                fullname,
                dob,
                email,
                glucose,
                haemoglobin,
                cholesterol,
                remarks,
                id
            )
        )

        conn.commit()
        conn.close()

        return redirect('/')

    patient = conn.execute(
        "SELECT * FROM patients WHERE id=?",
        (id,)
    ).fetchone()

    conn.close()

    return render_template(
        'edit.html',
        patient=patient
    )


if __name__ == '__main__':
    app.run(debug=True)