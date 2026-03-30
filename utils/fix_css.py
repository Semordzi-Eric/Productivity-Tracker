import glob
import re

new_css = """
.stButton > button {
    background: linear-gradient(135deg, #7C3AED, #06B6D4);
    color: white;
    border: none !important;
    border-radius: 10px;
    font-weight: 600;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.2);
}
.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 20px rgba(124,58,237,0.5);
}
.stButton > button:active {
    transform: translateY(1px);
}
"""

files = glob.glob(r"C:\Users\e.sena\Desktop\Perfomance Tracker\pages\*.py")
for f in files:
    with open(f, "r", encoding="utf-8") as file:
        content = file.read()
    
    # Multi-line regex to capture the old button css blocks
    pattern = r"\.stButton > button\s*\{[^}]+\}"
    content = re.sub(pattern, new_css.strip(), content)
    
    with open(f, "w", encoding="utf-8") as file:
        file.write(content)
