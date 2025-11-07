import os
import re
import docx2txt
import pdfplumber
from datetime import datetime

known_locations = [
    'Mumbai', 'Delhi', 'Bangalore', 'Hyderabad', 'Chennai', 'Pune',
    'Kolkata', 'Ahmedabad', 'Indore', 'Bhopal', 'Jabalpur', 'Noida',
    'Gurgaon', 'Mandla', 'Madhya Pradesh', 'Maharashtra', 'Uttar Pradesh',
    'Rajasthan', 'Punjab', 'Kerala', 'Goa', 'Assam', 'Jharkhand', 'Gujarat'
]

skill_keywords = [
    'Java', 'Python', 'Angular', 'React', 'Node.js', 'HTML', 'CSS',
    'JavaScript', 'C++', 'C#', 'PHP', 'SQL', 'MongoDB', 'Django',
    'Flask', 'Spring', 'Bootstrap'
]

def extract_text(file_path):
    text = ""
    if file_path.lower().endswith(".pdf"):
        try:
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        except:
            text = ""
    elif file_path.lower().endswith(".docx"):
        try:
            text = docx2txt.process(file_path)
        except:
            text = ""
    else:
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                text = f.read()
        except:
            text = ""
    return text

def extract_experience(text):
    patterns = [
        r'(?i)(\d+(?:\.\d+)?)\s*(?:\+)?\s*(?:years|yrs|yr)\s+of\s+experience',
        r'(?i)(\d+(?:\.\d+)?)\s*(?:years|yrs|yr)\s+experience',
        r'(?i)Experience\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*(?:years|yrs|yr)?'
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return f"{match.group(1)} years"

    date_range_pattern = r'(?i)(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*[\s\-.,]*(\d{4})\s*(?:to|–|-)\s*(Present|Now|(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*[\s\-.,]*(\d{4}))'
    matches = re.findall(date_range_pattern, text)
    if matches:
        for match in matches:
            try:
                start_year = int(match[1])
                end_year = datetime.now().year if 'Present' in match[2] or 'Now' in match[2] else int(match[4])
                duration = end_year - start_year
                if 0 <= duration <= 50:
                    return f"{duration}+ years"
            except:
                continue

    since_pattern = r'(?i)(?:since|from)\s+(\d{4})'
    match = re.search(since_pattern, text)
    if match:
        try:
            year = int(match.group(1))
            return f"{datetime.now().year - year} years"
        except:
            pass

    return "Not Found"

def extract_location(text):
    for loc in known_locations:
        if re.search(r'\b' + re.escape(loc) + r'\b', text, re.IGNORECASE):
            return loc
    return "Not Found"

def extract_skills(text):
    found_skills = []
    for skill in skill_keywords:
        if re.search(r'\b' + re.escape(skill) + r'\b', text, re.IGNORECASE):
            found_skills.append(skill)
    return ", ".join(found_skills) if found_skills else "Not Found"

def extract_name(text, email):
    lines = text.splitlines()
    email_username = email.split('@')[0] if email != "Not Found" else ""

    possible_names = []
    for line in lines[:10]:
        line = line.strip()
        if (
            line and line[0].isupper() and 2 <= len(line.split()) <= 4
            and not re.search(r'\d|@', line)
        ):
            possible_names.append(line)

    for name in possible_names:
        if email_username.lower() in name.lower().replace(" ", ""):
            return name

    return possible_names[0] if possible_names else "Unknown"

def extract_phone(text):
    phones = re.findall(r'\b\d{10}\b', text)
    return phones[0] if phones else "Not Found"

def parse_resume(file_path):
    text = extract_text(file_path)

    email_match = re.search(r'[\w\.-]+@[\w\.-]+', text)
    email = email_match.group() if email_match else "Not Found"

    return {
        "name": extract_name(text, email),
        "email": email,
        "phone": extract_phone(text),
        "experience": extract_experience(text),
        "skills": extract_skills(text),
        "location": extract_location(text)
    }
