import glob
import re

files = glob.glob(r"C:\Users\e.sena\Desktop\Perfomance Tracker\pages\*.py")
files.append(r"C:\Users\e.sena\Desktop\Perfomance Tracker\app.py")

for f in files:
    with open(f, "r", encoding="utf-8") as file:
        content = file.read()
    
    # Simple search and replace for specific st.markdown variants
    content = re.sub(r'st\.markdown\("([^"]*(?:<br>|</div>|&nbsp;)[^"]*)"\)', r'st.markdown("\1", unsafe_allow_html=True)', content)
    content = re.sub(r"st\.markdown\('([^']*(?:<br>|</div>|&nbsp;)[^']*)'\)", r"st.markdown('\1', unsafe_allow_html=True)", content)
    content = content.replace('st.markdown("<br>")', 'st.markdown("<br>", unsafe_allow_html=True)')
    content = content.replace("st.markdown('<br>')", "st.markdown('<br>', unsafe_allow_html=True)")
    
    # Fix f-strings missing it
    content = re.sub(r'st\.markdown\(f"([^"]*(?:<br>|</div>|&nbsp;)[^"]*)"\)', r'st.markdown(f"\1", unsafe_allow_html=True)', content)
    content = re.sub(r"st\.markdown\(f'([^']*(?:<br>|</div>|&nbsp;)[^']*)'\)", r"st.markdown(f'\1', unsafe_allow_html=True)", content)

    # Some multiline f-strings missing it? 
    # To be extremely safe, we will just find anything like `st.markdown(` that has `<br>` or `</div>`
    # and if it doesn't have `unsafe_allow_html` before the next `st.`, we append it. But Streamlit doesn't render `<br>` in multi-line strings unless it's html.
    
    with open(f, "w", encoding="utf-8") as file:
        file.write(content)
