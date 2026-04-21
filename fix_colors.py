import re

# Fix show_data_doh.html
filepath = '/home/haha/code/Graduate_Design/web_app/templates/show_data_doh.html'
with open(filepath, 'r') as f:
    html = f.read()

# Fix table
html = re.sub(r'<table style="font-size: 20px;">', '<table class="table table-dark table-striped table-bordered text-center" style="font-size: 20px;">', html)

# Fix D3 texts
html = html.replace('.text(function(d) { return d; });', '.style("fill", "#c9d1d9")\n                                .text(function(d) { return d; });')
html = html.replace('.text("各种类型流量占比");', '.style("fill", "#c9d1d9")\n                                .text("各种类型流量占比");')

with open(filepath, 'w') as f:
    f.write(html)

# Fix corr_analyze_doh.html
filepath = '/home/haha/code/Graduate_Design/web_app/templates/corr_analyze_doh.html'
with open(filepath, 'r') as f:
    html = f.read()
    
# Not much html in corr, but list can have custom styling
html = html.replace('<u1>', '<ul class="list-group list-group-flush list-group-dark text-light border">')
html = html.replace('</u1>', '</ul>')
html = html.replace('<li style="font-size: 20px;">', '<li class="list-group-item list-group-item-dark" style="font-size: 20px; background-color: var(--card-bg); color: var(--text-main);">')
with open(filepath, 'w') as f:
    f.write(html)

print("Fixed text colors in templates!")
