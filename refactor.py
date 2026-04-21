import os
import re

TEMPLATES_DIR = '/home/haha/code/Graduate_Design/web_app/templates'

# Generate base.html
base_content = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}加密恶意流量检测系统{% endblock %}</title>
    <link rel="icon" href="{{ url_for('static', filename='imgs/icon.svg') }}" type="image/x-icon" />
    <link rel="shortcut icon" href="{{ url_for('static', filename='imgs/icon.svg') }}" type="image/x-icon" />

    <!-- Bootstrap 5 CSS -->
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <!-- Font Awesome -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    <!-- Google Fonts -->
    <link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700&family=Roboto+Mono:wght@400;500&display=swap" rel="stylesheet">

    <style>
        :root {
            --bg-color: #0d1117;
            --card-bg: #161b22;
            --neon-blue: #00f0ff;
            --neon-green: #39ff14;
            --text-main: #c9d1d9;
            --text-muted: #8b949e;
        }

        body {
            background-color: var(--bg-color);
            color: var(--text-main);
            font-family: 'Roboto Mono', monospace;
            padding-top: 76px;
        }

        h1, h2, h3, h4, h5, h6, .navbar-brand {
            font-family: 'Orbitron', sans-serif;
            font-weight: 700;
            color: var(--neon-blue);
        }

        /* 导航栏样式 */
        .navbar {
            background-color: rgba(13, 17, 23, 0.95);
            backdrop-filter: blur(10px);
            border-bottom: 1px solid rgba(0, 240, 255, 0.2);
            box-shadow: 0 4px 30px rgba(0, 240, 255, 0.1);
        }

        .navbar-brand {
            color: var(--neon-blue) !important;
            text-shadow: 0 0 10px rgba(0, 240, 255, 0.5);
            font-size: 1.5rem;
        }

        .nav-link {
            color: var(--text-main) !important;
            transition: all 0.3s ease;
            position: relative;
        }

        .nav-link:hover, .nav-link.active {
            color: var(--neon-blue) !important;
            text-shadow: 0 0 8px rgba(0, 240, 255, 0.6);
        }

        .dropdown-menu {
            background-color: var(--card-bg);
            border: 1px solid rgba(0, 240, 255, 0.2);
            box-shadow: 0 10px 30px rgba(0,0,0,0.5);
        }

        .dropdown-item {
            color: var(--text-main);
            transition: all 0.2s;
        }

        .dropdown-item:hover {
            background-color: rgba(0, 240, 255, 0.1);
            color: var(--neon-blue);
        }

        /* Panel/Cards styling for old elements */
        .panel, .card {
            background-color: var(--card-bg);
            border: 1px solid rgba(0, 240, 255, 0.2);
            border-radius: 8px;
            color: var(--text-main);
            box-shadow: 0 4px 20px rgba(0,0,0,0.4);
        }
        
        .panel-heading, .card-header {
            background-color: rgba(0, 240, 255, 0.05);
            border-bottom: 1px solid rgba(0, 240, 255, 0.2);
            padding: 15px;
            font-weight: bold;
        }

        .table {
            color: var(--text-main);
            background-color: transparent;
        }
        .table-striped>tbody>tr:nth-of-type(odd)>* {
            color: var(--text-main);
            background-color: rgba(255,255,255,0.02);
        }
        .table-hover>tbody>tr:hover>* {
            color: var(--neon-blue);
            background-color: rgba(0,240,255,0.05);
        }
        thead {
            border-bottom: 2px solid var(--neon-blue);
        }

        /* Forms */
        .form-control {
            background-color: #0d1117;
            color: var(--text-main);
            border: 1px solid rgba(0, 240, 255, 0.3);
        }
        .form-control:focus {
            background-color: #0d1117;
            color: #fff;
            border-color: var(--neon-blue);
            box-shadow: 0 0 10px rgba(0, 240, 255, 0.3);
        }

        /* Buttons */
        .btn-primary, .btn-info, .btn-success {
            background-color: rgba(0, 240, 255, 0.1);
            color: var(--neon-blue);
            border: 1px solid var(--neon-blue);
            border-radius: 8px;
            transition: all 0.3s ease;
        }
        .btn-primary:hover, .btn-info:hover, .btn-success:hover {
            background-color: var(--neon-blue);
            color: #000;
            box-shadow: 0 0 15px rgba(0, 240, 255, 0.8);
            border-color: var(--neon-blue);
        }
        
        /* User Badge */
        .user-badge {
            background: rgba(255, 255, 255, 0.05);
            padding: 5px 15px;
            border-radius: 20px;
            border: 1px solid rgba(255,255,255,0.1);
        }

        /* Flash */
        .alert {
            background: rgba(0, 240, 255, 0.1);
            border: 1px solid var(--neon-blue);
            color: var(--text-main);
        }

        {% block extra_css %}{% endblock %}
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark fixed-top">
        <div class="container">
            <a class="navbar-brand" href="{{ url_for('home') }}">
                <i class="fa-solid fa-shield-virus"></i> NIDS-AI
            </a>
            <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navbarNav">
                <span class="navbar-toggler-icon"></span>
            </button>
            <div class="collapse navbar-collapse" id="navbarNav">
                <ul class="navbar-nav me-auto">
                    <li class="nav-item">
                        <a class="nav-link" href="{{ url_for('home') }}">主页</a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" href="{{ url_for('upload_file') }}">上传文件</a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" href="{{ url_for('parse_file') }}">解析文件</a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" href="{{ url_for('files_list') }}">解析结果</a>
                    </li>
                    <li class="nav-item">
                        <a class="nav-link" href="{{ url_for('predict') }}">最终检测</a>
                    </li>
                    <li class="nav-item dropdown">
                        <a class="nav-link dropdown-toggle" href="#" data-bs-toggle="dropdown">相关细节</a>
                        <ul class="dropdown-menu">
                            <li><a class="dropdown-item" href="{{ url_for('data_doh_show') }}"><i class="fa-solid fa-database me-2"></i> DOH 模型数据</a></li>
                            <li><hr class="dropdown-divider"></li>
                            <li><a class="dropdown-item" href="https://www.unb.ca/cic/datasets/dohbrw-2020.html" target="_blank"><i class="fa-solid fa-link me-2"></i> DOH 数据源</a></li>
                        </ul>
                    </li>
                </ul>
                <ul class="navbar-nav ms-auto align-items-center">
                    {% if current_user_id %}
                        {% if current_user_role == 'admin' %}
                            <li class="nav-item me-3">
                                <a class="nav-link text-warning" href="{{ url_for('audit_logs') }}"><i class="fa-solid fa-clipboard-list"></i> 审计日志</a>
                            </li>
                        {% endif %}
                        <li class="nav-item dropdown">
                            <a class="nav-link dropdown-toggle user-badge text-white" href="#" data-bs-toggle="dropdown">
                                <i class="fa-solid fa-user-astronaut text-info"></i> {{ current_username }}
                            </a>
                            <ul class="dropdown-menu dropdown-menu-end">
                                <li><a class="dropdown-item text-danger" href="{{ url_for('logout') }}"><i class="fa-solid fa-right-from-bracket me-2"></i> 退出登录</a></li>
                            </ul>
                        </li>
                    {% else %}
                        <li class="nav-item me-2">
                            <a class="btn btn-cyber btn-sm" href="{{ url_for('login') }}"><i class="fa-solid fa-right-to-bracket"></i> 登录</a>
                        </li>
                        <li class="nav-item">
                            <a class="btn btn-outline-light btn-sm" href="{{ url_for('register') }}"><i class="fa-solid fa-user-plus"></i> 注册</a>
                        </li>
                    {% endif %}
                </ul>
            </div>
        </div>
    </nav>

    <div class="container mb-5">
        <div class="mt-3">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% if messages %}
                    {% for category, message in messages %}
                        <div class="alert alert-{{ category }} alert-dismissible fade show shadow" role="alert">
                            <i class="fa-solid fa-circle-info me-2"></i> {{ message }}
                            <button type="button" class="btn-close btn-close-white" data-bs-dismiss="alert"></button>
                        </div>
                    {% endfor %}
                {% endif %}
            {% endwith %}
        </div>

        {% block content %}{% endblock %}
    </div>

    <!-- Bootstrap 5 Bundle JS -->
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
    {% block scripts %}{% endblock %}
</body>
</html>
"""

with open(os.path.join(TEMPLATES_DIR, 'base.html'), 'w') as f:
    f.write(base_content)

# Regex to extract body content from old HTMLs
body_pattern = re.compile(r'<body[^>]*>(.*?)</body>', re.IGNORECASE | re.DOTALL)
container_pattern = re.compile(r'<div class="container[A-Za-z0-9_ -]*">(.*?)</div>', re.IGNORECASE | re.DOTALL)

for file in os.listdir(TEMPLATES_DIR):
    if file.endswith('.html') and file != 'base.html':
        filepath = os.path.join(TEMPLATES_DIR, file)
        with open(filepath, 'r') as f:
            content = f.read()

        new_content = "{% extends 'base.html' %}\n\n"

        if file == 'index.html':
            # Index gets special pure content treatment
            hero_carousel = """
{% block content %}
<style>
/* Hero Section */
.hero-section { background: linear-gradient(135deg, #101625 0%, #1a2235 100%); border: 1px solid rgba(0, 240, 255, 0.15); border-radius: 12px; padding: 4rem 2rem; margin-bottom: 2rem; box-shadow: 0 0 40px rgba(0, 240, 255, 0.05); text-align: center; position: relative; overflow: hidden; }
.hero-section::before { content: ''; position: absolute; top: 0; left: 0; width: 100%; height: 100%; background: url("data:image/svg+xml,%3Csvg width='20' height='20' viewBox='0 0 20 20' xmlns='http://www.w3.org/2000/svg'%3E%3Ccircle cx='3' cy='3' r='1' fill='%2300f0ff' fill-opacity='0.1'/%3E%3C/svg%3E"); pointer-events: none; }
.hero-section h1 { color: var(--neon-blue); font-size: 3rem; text-shadow: 0 0 20px rgba(0, 240, 255, 0.4); animation: pulse-glow 3s infinite alternate; }
@keyframes pulse-glow { 0% { text-shadow: 0 0 10px rgba(0, 240, 255, 0.3); } 100% { text-shadow: 0 0 30px rgba(0, 240, 255, 0.7), 0 0 10px rgba(0, 240, 255, 0.5); } }
/* Carousel */
.carousel-wrapper { border: 1px solid rgba(57, 255, 20, 0.3); border-radius: 12px; overflow: hidden; box-shadow: 0 0 30px rgba(57, 255, 20, 0.1); background-color: var(--card-bg); margin-bottom: 3rem; }
#cyberCarousel .carousel-item img { width: 100%; height: 450px; object-fit: cover; opacity: 0.85; filter: sepia(20%) hue-rotate(180deg) saturate(120%); transition: all 0.5s ease; }
#cyberCarousel:hover .carousel-item img { opacity: 1; filter: none; }
.btn-cyber { background-color: rgba(0, 240, 255, 0.1); color: var(--neon-blue); border: 1px solid var(--neon-blue); border-radius: 8px; padding: 0.5rem 1.5rem; font-family: 'Orbitron', sans-serif; transition: all 0.3s ease; }
.btn-cyber:hover { background-color: var(--neon-blue); color: #000; box-shadow: 0 0 15px rgba(0, 240, 255, 0.8); }
</style>
<div class="hero-section">
    <h1>分析系统 - 启动，<span class="text-white">{{ current_username if current_username else '安全分析师' }}</span></h1>
    <p class="mt-3">基于人工智能的加密恶意流量深度检测分析平台。</p>
    <p>构建安全、透视未知、智能识别网络中的暗流。</p>
    <div class="mt-4">
        <a href="{{ url_for('upload_file') }}" class="btn btn-cyber btn-lg"><i class="fa-solid fa-radar-border"></i> 开启防御扫描</a>
    </div>
</div>
<div class="carousel-wrapper">
    <div id="cyberCarousel" class="carousel slide" data-bs-ride="carousel">
        <div class="carousel-inner">
            <div class="carousel-item active" data-bs-interval="3000">
                <img src="{{ url_for('static', filename='imgs/p5.jpg') }}" alt="解析">
            </div>
            <div class="carousel-item" data-bs-interval="3000">
                <img src="{{ url_for('static', filename='imgs/p3.jpg') }}" alt="AI 识别">
            </div>
            <div class="carousel-item" data-bs-interval="3000">
                <img src="{{ url_for('static', filename='imgs/p6.jpg') }}" alt="安全审计">
            </div>
        </div>
    </div>
</div>
{% endblock %}
"""
            new_content += hero_carousel
        else:
            # Attempt to extract body strictly inside container or fallback to body content
            # Skip old navbars if present
            # Remove old container wrapping, flash blocks if any
            body_match = body_pattern.search(content)
            inner_html = ""
            if body_match:
                inner_html = body_match.group(1)
            else:
                inner_html = content # fallback
            
            # Remove old navbars 
            inner_html = re.sub(r'<nav.*?</nav>', '', inner_html, flags=re.DOTALL)
            # Remove old flashes 
            inner_html = re.sub(r'\{% with messages = get_flashed_messages.*?\{% endwith %\}', '', inner_html, flags=re.DOTALL)

            # Convert panel to card for BS5 compatibility on older pages
            inner_html = inner_html.replace('panel panel-primary', 'card')
            inner_html = inner_html.replace('panel panel-default', 'card')
            inner_html = inner_html.replace('panel-heading', 'card-header')
            inner_html = inner_html.replace('panel-title', 'h4 mb-0')
            inner_html = inner_html.replace('panel-body', 'card-body')

            new_content += "{% block content %}\n"
            new_content += inner_html
            new_content += "\n{% endblock %}"

        with open(filepath, 'w') as f:
            f.write(new_content)

print("Refactoring complete.")
