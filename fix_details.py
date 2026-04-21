import re
import os

filepath = '/home/haha/code/Graduate_Design/web_app/templates/base.html'
with open(filepath, 'r') as f:
    html = f.read()

# 1. Add data-bs-theme="dark" to html tag to fix Bootstrap dark colors automatically
html = re.sub(r'<html lang="zh-CN">', '<html lang="zh-CN" data-bs-theme="dark">', html)

# 2. Fix the dropdown menu to include the other DOH algorithm analysis pages
old_dropdown = """<a class="nav-link dropdown-toggle" href="#" data-bs-toggle="dropdown">相关细节</a>
                        <ul class="dropdown-menu">
                            <li><a class="dropdown-item" href="{{ url_for('data_doh_show') }}"><i class="fa-solid fa-database me-2"></i> DOH 模型数据</a></li>
                            <li><hr class="dropdown-divider"></li>
                            <li><a class="dropdown-item" href="https://www.unb.ca/cic/datasets/dohbrw-2020.html" target="_blank"><i class="fa-solid fa-link me-2"></i> DOH 数据源</a></li>
                        </ul>"""

new_dropdown = """<a class="nav-link dropdown-toggle" href="#" data-bs-toggle="dropdown">相关细节</a>
                        <ul class="dropdown-menu">
                            <li><h6 class="dropdown-header">DOH 分析</h6></li>
                            <li><a class="dropdown-item" href="{{ url_for('data_doh_show') }}"><i class="fa-solid fa-database me-2"></i> DOH 数据集概览</a></li>
                            <li><a class="dropdown-item" href="{{ url_for('corr_analysis_doh') }}"><i class="fa-solid fa-magnifying-glass-chart me-2"></i> 相关性分析 (Corr)</a></li>
                            <li><a class="dropdown-item" href="{{ url_for('boruta_doh') }}"><i class="fa-solid fa-filter me-2"></i> 特征筛选 (Boruta)</a></li>
                            <li><a class="dropdown-item" href="{{ url_for('feature_lighting_doh') }}"><i class="fa-solid fa-bolt me-2"></i> 轻量化特征 (Feature LT)</a></li>
                            <li><hr class="dropdown-divider"></li>
                            <li><a class="dropdown-item" href="https://www.unb.ca/cic/datasets/dohbrw-2020.html" target="_blank"><i class="fa-solid fa-link me-2"></i> DOH 数据源</a></li>
                        </ul>"""

html = html.replace(old_dropdown, new_dropdown)

with open(filepath, 'w') as f:
    f.write(html)
print("Updated base.html navigation and dark theme.")
