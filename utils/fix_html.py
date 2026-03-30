import glob
import re
import sys

files = glob.glob(r"C:\Users\e.sena\Desktop\Perfomance Tracker\pages\*.py")

# Regex to find `st.markdown("...<br>...")` or `st.markdown("...</div>...")` lacking unsafe_allow_html
# We match `st.markdown(` followed by string literals that contain <br> or </div> 
# and do NOT contain `unsafe_allow_html=True` inside the parenthesis.

changed_count = 0

for f in files:
    with open(f, "r", encoding="utf-8") as file:
        content = file.read()
    
    # We'll just replace literal `st.markdown("<br>")`
    content = content.replace('st.markdown("<br>")', 'st.markdown("<br>", unsafe_allow_html=True)')
    content = content.replace("st.markdown('<br>')", "st.markdown('<br>', unsafe_allow_html=True)")
    
    # And ones with extra text
    content = content.replace('st.markdown("<br>**💡 Recommendations**")', 'st.markdown("<br>**💡 Recommendations**", unsafe_allow_html=True)')
    
    # For </div> without unsafe:
    # Actually, let's catch `st.markdown('</div>')`
    content = content.replace("st.markdown('</div>')", "st.markdown('</div>', unsafe_allow_html=True)")
    content = content.replace('st.markdown("</div>")', 'st.markdown("</div>", unsafe_allow_html=True)')
    
    with open(f, "w", encoding="utf-8") as file:
        file.write(content)

print(f"Done processing pages.")
