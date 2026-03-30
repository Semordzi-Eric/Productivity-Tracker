import glob
import re

files = glob.glob(r"C:\Users\e.sena\Desktop\Perfomance Tracker\pages\*.py")
files.append(r"C:\Users\e.sena\Desktop\Perfomance Tracker\app.py")

for f in files:
    with open(f, "r", encoding="utf-8") as file:
        content = file.read()
    
    # We will find all st.markdown(*) calls.
    # To do this safely, we will split by "st.markdown("
    parts = content.split("st.markdown(")
    new_content = parts[0]
    
    for part in parts[1:]:
        # Find the matching closing parenthesis for this st.markdown call
        open_parens = 1
        i = 0
        in_string = False
        string_char = ''
        
        while i < len(part) and open_parens > 0:
            char = part[i]
            if char in ("'", '"') and (i == 0 or part[i-1] != '\\'):
                # Check for triple quotes
                if part[i:i+3] == char*3:
                    if not in_string:
                        in_string = True
                        string_char = char*3
                        i += 2
                    elif string_char == char*3:
                        in_string = False
                        string_char = ''
                        i += 2
                else:
                    if not in_string:
                        in_string = True
                        string_char = char
                    elif string_char == char:
                        in_string = False
                        string_char = ''
            
            if not in_string:
                if char == '(':
                    open_parens += 1
                elif char == ')':
                    open_parens -= 1
            i += 1
        
        # 'i-1' is the index of the closing ')'
        args_text = part[:i-1]
        rest_of_text = part[i-1:]
        
        if ("<br>" in args_text or "</div>" in args_text or "<div" in args_text) and "unsafe_allow_html" not in args_text:
            # We found HTML but no unsafe string.
            # Append it to the args before the closing parenthesis.
            args_text += ", unsafe_allow_html=True"
        
        new_content += "st.markdown(" + args_text + rest_of_text

    with open(f, "w", encoding="utf-8") as file:
        file.write(new_content)

print("done fixing HTML in all files.")
