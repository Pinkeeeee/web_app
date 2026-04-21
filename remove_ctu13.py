import re

filepath = '/home/haha/code/Graduate_Design/web_app/app.py'
with open(filepath, 'r') as f:
    lines = f.readlines()

new_lines = []
skip = False

for line in lines:
    if line.startswith('CTU13_'):
        continue
    
    if line.strip() == "'ctu13': {":
        skip = True
    if skip and line.strip() == "},":
        skip = False
        continue
    
    if skip:
        continue
        
    if line.startswith('@app.route(\'/data_show/ctu-13\')'):
        skip = True
        
    if skip and line.startswith('@app.route(\'/data_show/DOH\')'):
        skip = False
        
    if not skip:
        new_lines.append(line)

content = "".join(new_lines)
content = content.replace("dataset（ctu13/doh）", "dataset（doh）")

with open(filepath, 'w') as f:
    f.write(content)
print("Done")
