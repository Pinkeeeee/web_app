import glob
import re

for filepath in glob.glob('/home/haha/code/Graduate_Design/web_app/templates/*.html'):
    with open(filepath, 'r') as f:
        html = f.read()
    
    nuevo_html = re.sub(
        r'<div class="jumbotron">', 
        '<div class="jumbotron p-5 mb-4 rounded-3 border border-secondary shadow" style="background-color: var(--card-bg); color: var(--text-main);">', 
        html
    )
    
    if nuevo_html != html:
        with open(filepath, 'w') as f:
            f.write(nuevo_html)
            print(f"Fixed jumbotron in {filepath}")
