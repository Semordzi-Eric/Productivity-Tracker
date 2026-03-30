import glob
import re

files = glob.glob(r"C:\Users\e.sena\Desktop\Perfomance Tracker\pages\*.py")
files.append(r"C:\Users\e.sena\Desktop\Perfomance Tracker\app.py")

for f in files:
    with open(f, "r", encoding="utf-8") as file:
        content = file.readlines()
    
    for i, line in enumerate(content):
        if 'st.markdown' in line:
            # check if it contains common tags
            if ('<br>' in line or '</div>' in line or '&nbsp;' in line) and 'unsafe_allow_html=True' not in line:
                print(f"{f}:{i+1}:{line.strip()}")
