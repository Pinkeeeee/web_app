import numpy as np
import pandas as pd
from flask import Flask, request, render_template,redirect,url_for,flash
from flask_caching import Cache
from werkzeug.utils import secure_filename
import pickle
import os
import subprocess
import shutil
import shlex
from flask import jsonify 
from flask_bootstrap import Bootstrap 
import zat
import sys
import seaborn as sns
import matplotlib.pyplot as plt
from boruta import BorutaPy
from sklearn.feature_selection import SelectKBest
from sklearn.feature_selection import chi2
from sklearn.feature_selection import mutual_info_classif
from sklearn.ensemble import RandomForestClassifier
from zat.log_to_dataframe import LogToDataFrame
from zat.dataframe_to_matrix import DataFrameToMatrix
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
from sklearn.metrics import precision_score
from sklearn.metrics import f1_score
from sklearn.metrics import roc_auc_score
from sklearn.metrics import roc_curve
from sklearn.metrics import confusion_matrix
from sklearn import metrics
from xgboost import XGBClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.svm import SVC
import time
import json
import io
import sqlite3
import functools
from flask import session, g
from werkzeug.security import generate_password_hash, check_password_hash

APP_DIR = os.path.dirname(os.path.abspath(__file__))

# -----------------------------
# 训练数据与中间结果文件路径
# -----------------------------

DOH_CORR_FEATURES_PATH = os.path.join(APP_DIR, 'doh_corr_features.csv')
DOH_CORR_X_PATH = os.path.join(APP_DIR, 'doh_corr_X.npy')
DOH_Y_PATH = os.path.join(APP_DIR, 'doh_y.npy')
DOH_CORR_HEATMAP_PATH = os.path.join(APP_DIR, 'static', 'imgs', 'doh_corr_heatmap.png')
DOH_BORUTA_FEATURES_PATH = os.path.join(APP_DIR, 'doh_boruta_features.csv')
DOH_BORUTA_X_PATH = os.path.join(APP_DIR, 'doh_boruta_X.npy')
DOH_BORUTA_MODEL_RESULT_PATH = os.path.join(APP_DIR, 'doh_boruta_model_result.csv')
DOH_LIGHT_FEATURES_PATH = os.path.join(APP_DIR, 'doh_light_features.csv')
DOH_LIGHT_MODEL_RESULT_PATH = os.path.join(APP_DIR, 'doh_light_model_result.csv')

LOGS_DIR = os.path.join(APP_DIR, 'logs')
MODEL_ARTIFACT_DIR = os.path.join(APP_DIR, 'model_artifacts')


def _resolve_zeek_executable():
    """Resolve Zeek executable path from env, PATH, or common install locations."""
    env_zeek = os.environ.get('ZEEK_EXECUTABLE')
    if env_zeek and os.path.isfile(env_zeek) and os.access(env_zeek, os.X_OK):
        return env_zeek

    zeek_in_path = shutil.which('zeek')
    if zeek_in_path:
        return zeek_in_path

    common_paths = [
        '/usr/local/zeek-7.0.0/bin/zeek',
        '/opt/zeek/bin/zeek',
    ]
    for candidate in common_paths:
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate

    return None


def _resolve_flowmeter_script():
    """Resolve flowmeter script source: env path, vendored script, or package name."""
    env_flowmeter = os.environ.get('FLOWMETER_SCRIPT')
    if env_flowmeter and os.path.exists(env_flowmeter):
        return env_flowmeter

    vendored_load = os.path.join(APP_DIR, 'zeek_scripts', 'flowmeter', '__load__.zeek')
    if os.path.isfile(vendored_load):
        return vendored_load

    return 'flowmeter'

# conn.log 里用于建模的字段
_FEATURES_CONN = [
    'uid', 'orig_bytes', 'service', 'resp_bytes', 'conn_state',
    'missed_bytes', 'orig_pkts', 'orig_ip_bytes', 'resp_pkts', 'resp_ip_bytes'
]

_FEATURES_SSL = [
    'uid', 'curve', 'resumed', 'established', 'version',
    'cipher', 'subject', 'issuer'
]

_FEATURES_FLOW = [
    'uid', 'flow_duration', 'fwd_pkts_tot', 'bwd_pkts_tot', 'fwd_data_pkts_tot', 'bwd_data_pkts_tot',
    'fwd_pkts_per_sec', 'bwd_pkts_per_sec', 'flow_pkts_per_sec', 'down_up_ratio', 'fwd_header_size_tot',
    'fwd_header_size_min', 'fwd_header_size_max', 'bwd_header_size_tot', 'bwd_header_size_min',
    'bwd_header_size_max', 'flow_FIN_flag_count', 'flow_SYN_flag_count', 'flow_RST_flag_count',
    'fwd_PSH_flag_count', 'bwd_PSH_flag_count', 'flow_ACK_flag_count', 'fwd_URG_flag_count',
    'bwd_URG_flag_count', 'flow_CWR_flag_count', 'flow_ECE_flag_count', 'fwd_pkts_payload.max',
    'fwd_pkts_payload.min', 'fwd_pkts_payload.tot', 'fwd_pkts_payload.avg', 'fwd_pkts_payload.std',
    'bwd_pkts_payload.max', 'bwd_pkts_payload.min', 'bwd_pkts_payload.tot', 'bwd_pkts_payload.avg',
    'bwd_pkts_payload.std', 'flow_pkts_payload.min', 'flow_pkts_payload.max', 'flow_pkts_payload.tot',
    'flow_pkts_payload.avg', 'flow_pkts_payload.std', 'fwd_iat.min', 'fwd_iat.max', 'fwd_iat.tot',
    'fwd_iat.avg', 'fwd_iat.std', 'bwd_iat.max', 'bwd_iat.min', 'bwd_iat.tot', 'bwd_iat.avg',
    'bwd_iat.std', 'flow_iat.min', 'flow_iat.max', 'flow_iat.tot', 'flow_iat.avg', 'flow_iat.std',
    'payload_bytes_per_second', 'fwd_subflow_pkts', 'bwd_subflow_pkts', 'fwd_subflow_bytes',
    'bwd_subflow_bytes', 'fwd_bulk_bytes', 'bwd_bulk_bytes', 'fwd_bulk_packets', 'bwd_bulk_packets',
    'fwd_bulk_rate', 'bwd_bulk_rate', 'active.min', 'active.max', 'active.tot', 'active.avg',
    'active.std', 'idle.min', 'idle.max', 'idle.tot', 'idle.avg', 'idle.std', 'fwd_init_window_size',
    'bwd_init_window_size', 'fwd_last_window_size', 'bwd_last_window_size'
]

_DATASET_CONFIG = {
    'doh': {
        'label': 'DOH',
        'model_result_path': DOH_BORUTA_MODEL_RESULT_PATH,
        'train_x_path': DOH_CORR_X_PATH,
        'train_y_path': DOH_Y_PATH,
        'selected_features_path': DOH_CORR_FEATURES_PATH,
    }
}

_PREDICT_MODEL_CACHE = {}

app = Flask(__name__)#初始化APP
app.secret_key = 'LRC_iu'
cache = Cache(app, config={'CACHE_TYPE': 'simple'})
bootstrap = Bootstrap(app)
 
#创建文件夹，保存上传的文件
UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
#创建文件夹，保存解析后的日志文件
SAVE_FOLDER = 'logs'
if not os.path.exists(SAVE_FOLDER):
    os.makedirs(SAVE_FOLDER)
app.config['SAVE_FOLDER'] = SAVE_FOLDER
os.makedirs(MODEL_ARTIFACT_DIR, exist_ok=True)
#限制上传文件大小为40GB
app.config['MAX_CONTENT_LENGTH'] = 40 * 1024 * 1024 * 1024
app.config['UPLOAD_EXTENSIONS'] = ['pcap', 'pcapng','log'] 

DATABASE = os.path.join(APP_DIR, 'database.db')

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        cursor = db.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                action TEXT NOT NULL,
                ip_address TEXT,
                details TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        cursor.execute('SELECT * FROM users WHERE username = ?', ('admin',))
        if not cursor.fetchone():
            cursor.execute('INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)',
                           ('admin', generate_password_hash('admin123'), 'admin'))
        db.commit()

init_db()

def log_audit(action, details=""):
    user_id = session.get('user_id')
    ip_address = request.remote_addr
    db = get_db()
    db.execute('INSERT INTO audit_logs (user_id, action, ip_address, details) VALUES (?, ?, ?, ?)',
               (user_id, action, ip_address, details))
    db.commit()

def login_required(f):
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('请先登录', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            flash('需要管理员权限', 'danger')
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function

@app.context_processor
def inject_user():
    return dict(current_user_id=session.get('user_id'), current_user_role=session.get('role'), current_username=session.get('username'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            log_audit('LOGIN_SUCCESS')
            flash('登录成功！', 'success')
            return redirect(url_for('home'))
        flash('用户名或密码错误', 'danger')
        log_audit('LOGIN_FAILED', f'Attempted username: {username}')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        try:
            db.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)',
                       (username, generate_password_hash(password)))
            db.commit()
            flash('注册成功，请登录', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('该用户名已被注册', 'danger')
    return render_template('register.html')

@app.route('/logout')
def logout():
    log_audit('LOGOUT')
    session.clear()
    flash('您已退出登录', 'info')
    return redirect(url_for('login'))

@app.route('/admin/audit')
@admin_required
def audit_logs():
    db = get_db()
    logs = db.execute('''
        SELECT audit_logs.*, users.username 
        FROM audit_logs 
        LEFT JOIN users ON audit_logs.user_id = users.id 
        ORDER BY timestamp DESC LIMIT 100
    ''').fetchall()
    return render_template('audit.html', logs=logs)

def _count_log_files(folder_path):
    """统计目录下 .log 文件数量（递归），用于数据概览页面展示。"""
    if not os.path.isdir(folder_path):
        return 0
    total = 0
    for _, _, files in os.walk(folder_path):
        total += sum(1 for f in files if f.endswith('.log'))
    return total


def _load_model_performance(csv_path):
    """读取离线评估结果CSV并转换为前端可直接消费的JSON记录。"""
    model_result = pd.read_csv(csv_path, index_col=0)
    model_result = model_result.apply(pd.to_numeric, errors='coerce').fillna(0)
    records = []
    for model_name, row in model_result.iterrows():
        records.append({
            "model": str(model_name),
            "accuracy": float(row.get('accuracy', 0)),
            "precision": float(row.get('precision', 0)),
            "f1": float(row.get('f1', 0)),
            "auc": float(row.get('auc', 0)),
            "TPR": float(row.get('TPR', 0)),
            "FPR": float(row.get('FPR', 0)),
            "run_time": float(row.get('run_time', 0)),
        })
    return model_result, records


def _is_allowed_file(filename):
    """校验上传文件扩展名是否在白名单内。"""
    return filename.rsplit('.', 1)[-1].lower() in app.config['UPLOAD_EXTENSIONS']


def _get_model_artifact_path(dataset_key):
    """根据数据集键名拼接离线模型工件路径。"""
    return os.path.join(MODEL_ARTIFACT_DIR, f'{dataset_key}_artifact.pkl')


def _load_model_artifact(dataset_key):
    """加载离线训练好的模型工件，并使用内存缓存减少重复IO。"""
    cache_key = f'artifact::{dataset_key}'
    if cache_key in _PREDICT_MODEL_CACHE:
        return _PREDICT_MODEL_CACHE[cache_key]

    artifact_path = _get_model_artifact_path(dataset_key)
    if not os.path.exists(artifact_path):
        raise FileNotFoundError(
            f"缺少离线模型工件: {artifact_path}。请先运行: "
            f"python web_app/model/train_offline.py --dataset {dataset_key}"
        )

    with open(artifact_path, 'rb') as f:
        bundle = pickle.load(f)

    if 'model' not in bundle:
        raise ValueError(f'模型工件格式错误: {artifact_path}')

    _PREDICT_MODEL_CACHE[cache_key] = bundle
    return bundle


def _resolve_log_dir(log_dir_input):
    """将用户输入目录解析为绝对路径。

    - 输入绝对路径：直接规范化
    - 输入相对路径：默认拼接到 logs 根目录下
    """
    if not log_dir_input:
        return ''
    candidate = log_dir_input.strip()
    if os.path.isabs(candidate):
        return os.path.abspath(candidate)
    return os.path.abspath(os.path.join(LOGS_DIR, candidate))


def _read_zeek_log_dataframe(log_path):
    """读取 Zeek 日志。

    优先使用 ZAT 标准解析；若失败，回退到手工解析 #fields 与数据行。
    """
    try:
        return LogToDataFrame().create_dataframe(log_path)
    except Exception as ex:
        print(f"LogToDataFrame fallback for {log_path}: {ex}")

    fields = None
    data_lines = []
    with open(log_path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            if line.startswith('#fields'):
                fields = line.rstrip('\n').split('\t')[1:]
                continue
            if line.startswith('#'):
                continue
            if line.strip():
                data_lines.append(line)

    if not fields:
        raise ValueError(f"Cannot parse Zeek fields from: {log_path}")
    if not data_lines:
        return pd.DataFrame(columns=fields)

    return pd.read_csv(io.StringIO(''.join(data_lines)), sep='\t', names=fields)


def _safe_select_columns(df, columns, required_uid=True):
    """按给定列名安全选列，不存在的列会补空；可强制要求 uid 列可用。"""
    selected = df.reindex(columns=columns)
    if required_uid and ('uid' not in df.columns or selected['uid'].isna().all()):
        raise ValueError('uid column is missing in parsed log data')
    return selected


def _extract_features_from_log_dir(log_dir, selected_feature_names):
    """从单个日志目录抽取模型输入特征矩阵。

    流程：读取 conn/ssl/flowmeter -> 以 uid 合并 -> 过滤 TLS 建立流 ->
    对齐到训练期特征顺序 -> 数值化矩阵。
    """
    conn_path = os.path.join(log_dir, 'conn.log')
    ssl_path = os.path.join(log_dir, 'ssl.log')
    flow_path = os.path.join(log_dir, 'flowmeter.log')
    for p in [conn_path, ssl_path, flow_path]:
        if not os.path.exists(p):
            raise FileNotFoundError(f'Missing required log file: {p}')

    df_conn = _read_zeek_log_dataframe(conn_path)
    df_ssl = _read_zeek_log_dataframe(ssl_path)
    df_flow = _read_zeek_log_dataframe(flow_path)

    feature_df_conn = _safe_select_columns(df_conn, _FEATURES_CONN)
    feature_df_ssl = _safe_select_columns(df_ssl, _FEATURES_SSL)
    feature_df_flow = _safe_select_columns(df_flow, _FEATURES_FLOW)

    df_f1 = pd.merge(feature_df_flow, feature_df_conn, how='outer', on='uid')
    df_fsm = pd.merge(df_f1, feature_df_ssl, how='outer', on='uid')
    df_onlytls = df_fsm.dropna(subset=['version'])
    df_onlytls = df_onlytls.query("established == 'T'")
    if df_onlytls.empty:
        raise ValueError('No complete TLS flows found in the selected log folder.')

    X_df = df_onlytls.copy()
    if 'flow_duration' in X_df.columns:
        if pd.api.types.is_timedelta64_dtype(X_df['flow_duration']):
            X_df['flow_duration'] = X_df['flow_duration'].dt.total_seconds()
    X_df = X_df.reindex(columns=selected_feature_names, fill_value=0)
    X_df = X_df.replace([np.inf, -np.inf], 0).fillna(0)

    X_sample = X_df.to_numpy(dtype=np.float32)
    return X_sample


def _list_log_folders():
    """列出 logs 目录下可选子目录，供预测页面下拉框展示。"""
    if not os.path.isdir(LOGS_DIR):
        return []
    folders = [d for d in os.listdir(LOGS_DIR) if os.path.isdir(os.path.join(LOGS_DIR, d))]
    folders.sort()
    return folders


@app.route("/")
@login_required
def home():
    log_audit('VIEW_HOME')
    """
    输入：
    - 无（浏览器 GET 请求首页）
    处理：
    - 读取上传目录文件列表（当前页面未直接使用）
    - 渲染系统首页模板
    输出：
    - 返回 index.html 页面
    """
    files = os.listdir(app.config['UPLOAD_FOLDER']) #获取文件夹下的文件列表
    return render_template("index.html")

@app.route('/upload', methods=['GET', 'POST'])
@login_required
def upload_file():
    log_audit('ACCESS_UPLOAD_PAGE')
    """
    输入：
    - GET：无
    - POST：multipart/form-data 中的 file 字段
    处理：
    - 校验请求是否包含文件、扩展名是否合法、文件是否重名
    - 使用 secure_filename 清洗文件名并保存到 uploads 目录
    - 通过 flash 回传状态消息
    输出：
    - 返回 upload.html 页面（成功或失败信息通过 flash 显示）
    """
    if request.method == 'POST':
        # --- Debug Print Start ---
        print("\n=== DEBUG INFO ===")
        print("content_type:", request.content_type)
        print("content_length:", request.content_length)
        print("request.files keys:", list(request.files.keys()))
        print("request.form keys:", list(request.form.keys()))
        print("==================\n")
        # --- Debug Print End ---

        # Check if the file is part of the request
        if 'file' not in request.files:
            flash('请求中未包含文件字段')
            return redirect(request.url)
        f = request.files['file']
        # 判断文件是否符合要求
        if f.filename == '':
            flash('未选择文件')
            return redirect(request.url)
            #return render_template('upload_index.html')
        if not _is_allowed_file(f.filename):
            flash('文件类型不支持')
            return redirect(request.url)
            #return render_template('upload_index.html')
        # 保存文件
        filename = secure_filename(f.filename)
        if os.path.exists(os.path.join(app.config['UPLOAD_FOLDER'], filename)):
            flash('文件已存在')
            return redirect(request.url)
            #return render_template('upload_index.html')
        else:
            f.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            flash('文件上传成功')
    return render_template('upload.html')


@app.route('/import_local', methods=['POST'])
def import_local_file():
    """
    输入：
    - POST 表单字段 local_path（服务器本地文件绝对/相对路径）
    处理：
    - 校验路径存在性、文件名合法性、扩展名白名单与重名冲突
    - 将本地文件复制到 uploads 目录
    输出：
    - 重定向到上传页面，并通过 flash 返回导入结果
    """
    local_path = request.form.get('local_path', '').strip()
    if local_path == '':
        flash('请输入服务器本地文件路径')
        return redirect(url_for('upload_file'))

    src_path = os.path.abspath(os.path.expanduser(local_path))
    if not os.path.isfile(src_path):
        flash('本地文件不存在')
        return redirect(url_for('upload_file'))

    filename = secure_filename(os.path.basename(src_path))
    if filename == '':
        flash('文件名无效')
        return redirect(url_for('upload_file'))

    if not _is_allowed_file(filename):
        flash('文件类型不支持')
        return redirect(url_for('upload_file'))

    dst_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    if os.path.exists(dst_path):
        flash('文件已存在')
        return redirect(url_for('upload_file'))

    shutil.copy2(src_path, dst_path)
    flash('本地文件导入成功')
    return redirect(url_for('upload_file'))

@app.route('/Parse', methods=['GET', 'POST'])
@login_required
def parse_file():
    log_audit('ACCESS_PARSE_PAGE')
    """
    输入：
    - GET：无
    - POST：file_name（待解析的上传文件名）
    处理：
    - 调用 Zeek(flowmeter) 将 pcap/pcapng 解析为日志
    - 若解析失败且疑似链路层格式问题，自动尝试 editcap/tshark 修复后重试
    - 将解析结果保存到 logs/<文件名去后缀>/ 目录
    输出：
    - 返回 parse.html，并在成功时回显 parsed_log_dir
    """
    files = os.listdir(app.config['UPLOAD_FOLDER'])
    parsed_log_dir = ''
    parse_success = False
    if request.method == 'POST':
        file_name = request.form.get('file_name') #获取文件名
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], file_name) #获取文件路径

        #获取文件名
        base_name = os.path.splitext(file_name)[0]
        #创建子目录
        output_dir = os.path.join(app.config['SAVE_FOLDER'], base_name)
        os.makedirs(output_dir, exist_ok=True)

        if not os.path.exists(file_path):
            return 'File does not exist'

        # 获取文件的绝对路径，防止切换目录后找不到文件
        abs_file_path = os.path.abspath(file_path)
        
        # 在Ubuntu终端使用命令“zeek flowmeter -C -r target pcap path -p save log path”解析上传文件夹里的pcap流量包
        # 优先从环境变量/PATH解析zeek路径，避免硬编码版本目录
        # 指定cwd=output_dir，让zeek直接在这个目录下生成日志文件，就不需要后面再移动了
        zeek_exec = _resolve_zeek_executable()
        if not zeek_exec:
            err_msg = (
                "未找到 zeek 可执行文件。请设置环境变量 ZEEK_EXECUTABLE，"
                "或将 zeek 所在目录加入 PATH。"
            )
            print(err_msg)
            flash(err_msg)
            return render_template("parse.html", files=files, parsed_log_dir=parsed_log_dir)

        flowmeter_script = _resolve_flowmeter_script()
        cmd = (
            f"{shlex.quote(zeek_exec)} {shlex.quote(flowmeter_script)} "
            f"-C -e 'redef SSL::log_include_server_certificate_subject_issuer = T; redef SSL::log_include_client_certificate_subject_issuer = T;' "
            f"-r {shlex.quote(abs_file_path)}"
        )
        print(f"Executing: {cmd} in {output_dir}")
        
        # 捕获输出以便调试
        process = subprocess.Popen(cmd, shell=True, cwd=output_dir, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        #等待子进程完成
        stdout, stderr = process.communicate()
        
        if process.returncode != 0:
            err_msg = stderr.decode('utf-8', errors='ignore')
            print(f"Zeek execution failed with RC={process.returncode}")
            print(f"STDERR: {err_msg}")
            
            # flowmeter脚本缺失时给出明确提示，避免误判为PCAP格式问题
            if "can't find flowmeter" in err_msg:
                flowmeter_hint = (
                    "Zeek 未找到 flowmeter 脚本。"
                    "已默认尝试项目内置脚本 zeek_scripts/flowmeter/__load__.zeek。"
                    "若仍失败，请检查该目录文件是否存在，"
                    "或设置环境变量 FLOWMETER_SCRIPT 指向有效脚本。"
                )
                print(flowmeter_hint)
                flash(flowmeter_hint)
                return render_template("parse.html", files=files, parsed_log_dir=parsed_log_dir)

            # --- 自动修复机制 Start ---
            # 当抓包文件链路层类型不一致时，尝试自动转码后再解析
            # 检测是否为接口类型不一致或其他PCAP格式错误
            if "interface has a type" in err_msg or "different from the type of the first interface" in err_msg or "pcap header" in err_msg:
                print("检测到PCAP接口类型不一致或格式错误，尝试自动修复...")
                
                # 定义修复后的文件名
                fixed_filename = "fixed_" + base_name + ".pcap" # 强制生成pcap格式
                fixed_pcap_path = os.path.join(output_dir, fixed_filename)
                abs_fixed_path = os.path.abspath(fixed_pcap_path)
                
                repair_success = False
                

                # 方案1: 使用 editcap 强制统一链路层类型 (转换为 Ethernet)
                # Zeek 对 Ethernet 支持最好，尝试强制转为 ether
                print(f"方案1: 尝试使用 editcap 将接口统一为 Ethernet...")
                # -T ether 强制封装为 Ethernet
                # -F pcap 强制转为标准 pcap (这会自动丢弃无法转换为 Ether 的包，或者重新封装)
                # 如果失败，可能是某些包无法转换
                editcap_cmd = f"editcap -F pcap -T ether '{abs_file_path}' '{abs_fixed_path}'"
                print(f"Executing: {editcap_cmd}")
                
                repair_process = subprocess.run(editcap_cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                
                if repair_process.returncode == 0:
                    print(f"editcap (ether) 修复成功")
                    repair_success = True
                else:
                    print(f"editcap (ether) 修复失败 RC={repair_process.returncode}")
                    print(f"STDERR: {repair_process.stderr.decode('utf-8', errors='ignore')}")
                    
                    # 方案2: 尝试统一为 Linux Cooked Mode (SLL)
                    # SLL (Type 113) 是一种通用的伪头部，可以兼容多种链路层
                    print(f"方案2: 尝试使用 editcap 将接口统一为 Linux SLL...")
                    editcap_cmd_sll = f"editcap -F pcap -T linux-sll '{abs_file_path}' '{abs_fixed_path}'"
                    print(f"Executing: {editcap_cmd_sll}")
                    
                    repair_process_sll = subprocess.run(editcap_cmd_sll, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    
                    if repair_process_sll.returncode == 0:
                         print(f"editcap (linux-sll) 修复成功")
                         repair_success = True
                    else:
                        print(f"editcap (linux-sll) 修复失败 RC={repair_process_sll.returncode}")
                        
                        # 方案3: 最后的手段 - 使用 tshark 强制重写
                        # tshark 通常能容忍更多错误
                        print(f"方案3: 尝试使用 tshark 强制重写...")
                        tshark_cmd = f"tshark -r '{abs_file_path}' -w '{abs_fixed_path}' -F pcap"
                        print(f"Executing: {tshark_cmd}")
                        
                        repair_process_tshark = subprocess.run(tshark_cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                        if repair_process_tshark.returncode == 0:
                            print(f"tshark 修复成功")
                            repair_success = True
                        else:
                            print(f"tshark 修复失败 RC={repair_process_tshark.returncode}")


                if repair_success:
                    print(f"修复完成，重试 Zeek 解析: {abs_fixed_path}")
                    
                    # 使用修复后的文件重试Zeek解析
                    retry_cmd = (
                        f"{shlex.quote(zeek_exec)} {shlex.quote(flowmeter_script)} "
                        f"-C -e 'redef SSL::log_include_server_certificate_subject_issuer = T; redef SSL::log_include_client_certificate_subject_issuer = T;' "
                        f"-r {shlex.quote(abs_fixed_path)}"
                    )
                    process_retry = subprocess.Popen(retry_cmd, shell=True, cwd=output_dir, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                    stdout_retry, stderr_retry = process_retry.communicate()
                    
                    if process_retry.returncode == 0:
                        print("Zeek重试解析成功！")
                        flash('解析成功 (已自动修复文件格式)')
                        parse_success = True
                    else:
                        print(f"Zeek重试失败 RC={process_retry.returncode}")
                        print(f"STDERR: {stderr_retry.decode('utf-8', errors='ignore')}")
                        flash(f"解析失败(重试): {stderr_retry.decode('utf-8', errors='ignore')}")
                else:
                    flash(f"文件格式错误且自动修复失败，请检查文件。")
            else:
                flash(f"解析失败: {err_msg}")
            # --- 自动修复机制 End ---
        else:
            print("Zeek execution successful")
            flash("解析成功")
            parse_success = True

        if parse_success:
            parsed_log_dir = base_name

        # 由于指定了cwd，日志文件已经生成在 output_dir 中，不需要再移动了
        # 下面的移动代码注释掉
        # 获取app.py所在的目录
        # app_dir = os.path.dirname(os.path.abspath(__file__))
        # 移动生成的日志文件到output_dir
        # for log_file in os.listdir(app_dir):
        #     if log_file.endswith('.log'):
        #         if os.path.exists(os.path.join(output_dir, log_file)):
        #             os.remove(os.path.join(output_dir, log_file))
        #         shutil.move(os.path.join(app_dir, log_file), output_dir)
        
    return render_template("parse.html", files=files, parsed_log_dir=parsed_log_dir)

@app.route('/api/files/', defaults={'path': ''})
@app.route('/api/files/<path:path>') 
def list_files_api(path):
    """
    输入：
    - 路径参数 path（logs 下的相对子路径）
    处理：
    - 扫描目标目录，分别收集子目录列表和文件列表
    输出：
    - 返回 JSON：{path, directories, files}
    """
    full_path = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'logs', path)  
    subdirs = [d for d in os.listdir(full_path) if os.path.isdir(os.path.join(full_path, d))]
    files = [f for f in os.listdir(full_path) if os.path.isfile(os.path.join(full_path, f))]
    return jsonify({'path': path, 'directories': subdirs, 'files': files})

@app.route('/files_list')
def files_list():
    """
    输入：
    - 无（GET 请求）
    处理：
    - 渲染文件浏览页面模板
    输出：
    - 返回 files.html 页面
    """
    return render_template('files.html')


@app.route('/show_data_DOH', methods=['GET', 'POST'])
@cache.cached(timeout=0)
def data_doh_show():
    """
    输入：
    - GET/POST（页面请求本身不依赖额外参数）
    处理：
    - 统计 DOH 数据集中良性与恶意家族目录的日志文件数量
    - 汇总生成展示字典
    输出：
    - 返回 show_data_doh.html 与样本规模统计
    """
    # 轻量模式：仅统计日志文件数量，避免导入模型脚本触发重计算
    base_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'CIC-IDS')
    Google_size = _count_log_files(os.path.join(base_dir, 'Benign_log', 'Google'))
    Cloudflare_size = _count_log_files(os.path.join(base_dir, 'Benign_log', 'Cloudflare'))
    dns2tcp1_size = _count_log_files(os.path.join(base_dir, 'Malicious_log', 'dns2tcp', 'merge'))
    dns2tcp2_size = _count_log_files(os.path.join(base_dir, 'Malicious_log', 'dns2tcp', 'merge1201'))
    dns2tcp3_size = _count_log_files(os.path.join(base_dir, 'Malicious_log', 'dns2tcp', 'merge1802'))
    dns2tcp4_size = _count_log_files(os.path.join(base_dir, 'Malicious_log', 'dns2tcp', 'merge2402'))
    dnscat2_1_size = _count_log_files(os.path.join(base_dir, 'Malicious_log', 'dnscat2', 'dnscat2_1201'))
    dnscat2_2_size = _count_log_files(os.path.join(base_dir, 'Malicious_log', 'dnscat2', 'dnscat2_1802'))
    iodine1_size = _count_log_files(os.path.join(base_dir, 'Malicious_log', 'iodine', 'iodine_1201'))
    iodine2_size = _count_log_files(os.path.join(base_dir, 'Malicious_log', 'iodine', 'iodine_1802'))
    benign_size = Google_size + Cloudflare_size
    dns2tcp_size = dns2tcp1_size + dns2tcp2_size + dns2tcp3_size + dns2tcp4_size
    dnscat2_size = dnscat2_1_size + dnscat2_2_size
    iodine_size = iodine1_size + iodine2_size
    Data = {
        "Benign": benign_size,
        "dns2tcp": dns2tcp_size,
        "dnscat2": dnscat2_size,
        "iodine": iodine_size,
    }
    return render_template('show_data_doh.html', data=Data)

@app.route('/corr_analysis_DOH', methods=['GET', 'POST'])
@cache.cached(timeout=0)
def corr_analysis_doh():
    """
    输入：
    - GET/POST（使用本地预处理后的 DOH 特征文件）
    处理：
    - 读取 DOH 特征并计算相关系数矩阵
    - 绘制并保存热力图
    输出：
    - 返回 corr_analyze_doh.html 与特征名列表
    """
    corr_features = pd.read_csv(DOH_CORR_FEATURES_PATH)
    corr_X = np.load(DOH_CORR_X_PATH)
    y = np.load(DOH_Y_PATH)
    #绘制热力图
    plt.figure(figsize=(20, 20))
    sns.heatmap(corr_features.corr(), annot=True, cmap='coolwarm', fmt=".2f")
    plt.savefig(DOH_CORR_HEATMAP_PATH)
    features = corr_features.columns
    return render_template('corr_analyze_doh.html', features=features)


def _build_models():
    """Create fresh model instances to avoid cross-route estimator state leakage."""
    return [
        RandomForestClassifier(n_jobs=-1, class_weight='balanced', max_depth=5, random_state=1),
        XGBClassifier(eval_metric='logloss', random_state=1),
        GaussianNB(),
        SVC()
    ]

_MODEL_NAMES = ['RF', 'XGB', 'GNB', 'SVC']


def _class_distribution(y):
    values, counts = np.unique(np.asarray(y), return_counts=True)
    return {int(v): int(c) for v, c in zip(values, counts)}


def _positive_scores(model, x_eval, y_pred):
    """Return continuous scores for ROC/AUC when available."""
    if hasattr(model, 'predict_proba'):
        proba = model.predict_proba(x_eval)
        if proba.ndim == 2 and proba.shape[1] > 1:
            return proba[:, 1]
        return proba.ravel()
    if hasattr(model, 'decision_function'):
        decision = model.decision_function(x_eval)
        return decision.ravel() if hasattr(decision, 'ravel') else decision
    return y_pred


def _evaluate_models(x_train, y_train, x_eval, y_eval, verbose=False, tag='EVAL'):
    """Evaluate all candidate models with a unified, leakage-free protocol."""
    rows = []
    for model_name, model in zip(_MODEL_NAMES, _build_models()):
        start = time.time()
        model.fit(x_train, y_train)
        y_pred = model.predict(x_eval)
        run_time = time.time() - start

        scores = _positive_scores(model, x_eval, y_pred)
        cm = confusion_matrix(y_eval, y_pred, labels=[0, 1])
        tn, fp, fn, tp = cm.ravel()
        tpr = (tp / (tp + fn)) if (tp + fn) else 0.0
        fpr = (fp / (fp + tn)) if (fp + tn) else 0.0

        try:
            auc = roc_auc_score(y_eval, scores)
        except ValueError:
            auc = 0.0

        row = {
            'model': model_name,
            'accuracy': float(accuracy_score(y_eval, y_pred)),
            'precision': float(precision_score(y_eval, y_pred, zero_division=0)),
            'f1': float(f1_score(y_eval, y_pred, zero_division=0)),
            'auc': float(auc),
            'TPR': float(tpr),
            'FPR': float(fpr),
            'run_time': float(run_time),
            'cm': cm,
        }
        rows.append(row)

        if verbose:
            print(f"[{tag}] {model_name} train_dist={_class_distribution(y_train)} eval_dist={_class_distribution(y_eval)} pred_dist={_class_distribution(y_pred)}")
            print(f"[{tag}] {model_name} confusion_matrix:\n{cm}")

    result_df = pd.DataFrame(
        [{
            'accuracy': r['accuracy'],
            'precision': r['precision'],
            'f1': r['f1'],
            'auc': r['auc'],
            'TPR': r['TPR'],
            'FPR': r['FPR'],
            'run_time': r['run_time'],
        } for r in rows],
        index=[r['model'] for r in rows]
    )
    records = [{k: r[k] for k in ['model', 'accuracy', 'precision', 'f1', 'auc', 'TPR', 'FPR', 'run_time']} for r in rows]
    return result_df, records

@app.route('/Boruta_ML_DOH', methods=['GET', 'POST'])
@cache.cached(timeout=0)
def boruta_doh():
    """
    输入：
    - GET/POST（使用本地 DOH 特征与标签文件）
    处理：
    - 优先读取已保存结果；否则执行 Boruta 特征筛选 + 多模型训练评估
    - 保存筛选后特征与模型指标文件
    输出：
    - 返回 boruta_ML_doh.html（性能指标、入选特征、前二模型）
    """
    # 优先读取已生成结果，避免每次请求都在线训练
    if os.path.exists(DOH_BORUTA_MODEL_RESULT_PATH) and os.path.exists(DOH_BORUTA_FEATURES_PATH):
        model_result, model_performance = _load_model_performance(DOH_BORUTA_MODEL_RESULT_PATH)
        boruta_features = pd.read_csv(DOH_BORUTA_FEATURES_PATH)
        boruta_selected_features = boruta_features.columns.tolist()
        top_two = model_result['precision'].nlargest(min(2, len(model_result)))
        best_two_model = top_two.index.tolist()
        model_result_json = json.dumps(model_performance)
        return render_template('boruta_ML_doh.html', model_result=model_result_json, features=boruta_selected_features, best_two_model=best_two_model)

    corr_features = pd.read_csv(DOH_CORR_FEATURES_PATH)
    corr_X = np.load(DOH_CORR_X_PATH)
    y = np.load(DOH_Y_PATH)
    idx = np.arange(len(y))
    train_idx, val_idx = train_test_split(idx, test_size=0.3, random_state=42, stratify=y)

    # Boruta 仅在训练集拟合，避免验证集标签泄漏
    model_rf = RandomForestClassifier(n_jobs=-1, class_weight='balanced', max_depth=5, random_state=1)
    boruta_selector = BorutaPy(model_rf, n_estimators='auto', verbose=2, random_state=1, max_iter=100)
    boruta_selector.fit(corr_X[train_idx], y[train_idx])

    boruta_selected_features = corr_features.columns[boruta_selector.support_].tolist()
    boruta_features = corr_features.loc[:, boruta_selected_features]
    boruta_features.to_csv(DOH_BORUTA_FEATURES_PATH, index=False)
    boruta_X = boruta_features.to_numpy(dtype=np.float32)
    np.save(DOH_BORUTA_X_PATH, boruta_X)

    model_result, model_performance = _evaluate_models(
        boruta_X[train_idx], y[train_idx], boruta_X[val_idx], y[val_idx], verbose=True, tag='BORUTA'
    )
    model_result.to_csv(DOH_BORUTA_MODEL_RESULT_PATH)

    top_two = model_result['precision'].nlargest(2)
    best_two_model = top_two.index.tolist()
    model_result_json = json.dumps(model_performance)
    return render_template('boruta_ML_doh.html', model_result=model_result_json, features=boruta_selected_features,best_two_model=best_two_model)

@app.route('/feature_lighting_DOH', methods=['GET', 'POST'])
@cache.cached(timeout=0)
def feature_lighting_doh():
    """
    输入：
    - GET/POST（依赖 DOH 的 Boruta 结果、特征矩阵和标签）
    处理：
    - 使用 MI/Chi2 迭代压缩特征并做并集融合
    - 在性能阈值约束下寻找更紧凑的特征集
    输出：
    - 返回 feature_LT_doh.html（特征集与模型性能）
    """
    # 轻量模式：优先读取轻量化阶段独立结果，避免在线迭代训练造成页面长时间阻塞
    if os.path.exists(DOH_LIGHT_MODEL_RESULT_PATH) and os.path.exists(DOH_LIGHT_FEATURES_PATH):
        _, model_performance = _load_model_performance(DOH_LIGHT_MODEL_RESULT_PATH)
        features = pd.read_csv(DOH_LIGHT_FEATURES_PATH).columns.tolist()
        # 兼容历史异常结果：特征数过小则忽略缓存并重新计算
        if len(features) >= 5:
            model_result_json = json.dumps(model_performance)
            return render_template('feature_LT_doh.html', model_result=model_result_json, features=features)

    #读取数据
    boruta_features = pd.read_csv(DOH_BORUTA_FEATURES_PATH)
    boruta_X = np.load(DOH_BORUTA_X_PATH)
    y = np.load(DOH_Y_PATH)

    # 轻量化阶段沿用固定验证集，避免与训练阶段交叉污染
    idx = np.arange(len(y))
    train_idx, val_idx = train_test_split(idx, test_size=0.3, random_state=42, stratify=y)
    y_train = y[train_idx]
    y_val = y[val_idx]

    def evaluate_candidate(feature_df, verbose=False, tag='LIGHT'):
        x_all = feature_df.to_numpy(dtype=np.float32)
        result_df, records = _evaluate_models(
            x_all[train_idx], y_train, x_all[val_idx], y_val, verbose=verbose, tag=tag
        )
        return result_df, records

    baseline_result_df, baseline_records = evaluate_candidate(boruta_features, verbose=True, tag='LIGHT_BASE')
    baseline_precision = [row['precision'] for row in baseline_records]
    top_two_idx = np.argsort(baseline_precision)[-2:][::-1]
    top1_idx, top2_idx = int(top_two_idx[0]), int(top_two_idx[1])
    top1_precision = baseline_precision[top1_idx]
    top2_precision = baseline_precision[top2_idx]

    stl_model_result_df = baseline_result_df.copy()
    stl_model_performance = baseline_records.copy()

    def mi_feature_select(num):
        # 特征打分仅在训练集上拟合，防止验证集泄漏
        selector = SelectKBest(mutual_info_classif, k=num).fit(boruta_X[train_idx], y_train)
        return selector.get_support(indices=True)
    
    def chi2_feature_select(num):
        selector = SelectKBest(chi2, k=num).fit(boruta_X[train_idx], y_train)
        return selector.get_support(indices=True)

    # 获取boruta_features的特征数
    feature_num = boruta_features.shape[1]
    NUM = feature_num
    min_feature_num = max(5, int(np.ceil(feature_num * 0.4)))
    feature_num = feature_num - 1
    X_union = boruta_features
    while feature_num >= min_feature_num:
        mi_index = mi_feature_select(feature_num)
        chi2_index = chi2_feature_select(feature_num)
        union_index = np.union1d(mi_index, chi2_index)
        candidate_union = boruta_features.iloc[:, union_index]

        # 本轮未产生更小特征集，继续尝试更小的k值，避免死循环
        if candidate_union.shape[1] >= NUM or candidate_union.shape[1] < min_feature_num:
            feature_num = feature_num - 1
            continue

        candidate_result_df, candidate_records = evaluate_candidate(candidate_union, verbose=False, tag='LIGHT_CAND')
        if candidate_records[top1_idx]['precision'] >= top1_precision * 0.95 and candidate_records[top2_idx]['precision'] >= top2_precision * 0.95:
            X_union = candidate_union
            NUM = X_union.shape[1]
            stl_model_result_df = candidate_result_df.copy()
            stl_model_performance = candidate_records.copy()
        
        feature_num = feature_num - 1

    # 打印最终轻量化特征集在验证集上的类别分布与混淆矩阵
    _, stl_model_performance = evaluate_candidate(X_union, verbose=True, tag='LIGHT_FINAL')
    stl_model_result_df = pd.DataFrame(stl_model_performance).set_index('model')[['accuracy', 'precision', 'f1', 'auc', 'TPR', 'FPR', 'run_time']]

    # 落盘轻量化阶段独立结果，供页面快速读取
    stl_model_result_df.to_csv(DOH_LIGHT_MODEL_RESULT_PATH)
    X_union.to_csv(DOH_LIGHT_FEATURES_PATH, index=False)

    model_result_json = json.dumps(stl_model_performance)
    features = X_union.columns.tolist()
    return render_template('feature_LT_doh.html', model_result=model_result_json,
                           features=features)


@app.route("/predict", methods=["GET", "POST"])
def predict():
    """
    输入：
    - GET：可选查询参数 log_dir（预填日志目录）
    - POST：dataset（doh）、log_dir（日志目录）
    处理：
    - 校验数据集参数、日志目录与特征文件存在性
    - 加载离线模型工件，抽取并对齐日志特征，执行批量预测
    - 统计恶意/良性流数量，给出最终标签
    输出：
    - 成功：返回 predict.html 与结果字典
    - 失败：flash 错误并重定向到预测页
    """
    if request.method == 'GET':
        preset_log_dir = request.args.get('log_dir', '').strip()
        return render_template('predict.html', log_folders=_list_log_folders(), preset_log_dir=preset_log_dir)

    dataset = request.form.get('dataset', 'doh').strip().lower()
    log_dir_input = request.form.get('log_dir', '').strip()
    if dataset not in _DATASET_CONFIG:
        flash('数据集参数错误，请选择 CTU-13 或 DOH')
        return redirect(url_for('predict'))

    resolved_log_dir = _resolve_log_dir(log_dir_input)
    if not resolved_log_dir or not os.path.isdir(resolved_log_dir):
        flash('日志目录不存在，请输入 logs 下的子目录或绝对路径')
        return redirect(url_for('predict', log_dir=log_dir_input))

    cfg = _DATASET_CONFIG[dataset]
    if not os.path.exists(cfg['selected_features_path']):
        flash(f"缺少特征文件: {cfg['selected_features_path']}")
        return redirect(url_for('predict', log_dir=log_dir_input))

    try:
        # 1) 读取训练期保留特征名
        # 2) 加载模型工件（模型 + 可选预处理器）
        # 3) 从日志目录抽取并对齐特征
        # 4) 输出流级统计与最终判定
        selected_features = pd.read_csv(cfg['selected_features_path']).columns.tolist()
        model_bundle = _load_model_artifact(dataset)
        X_sample = _extract_features_from_log_dir(resolved_log_dir, selected_features)
        preprocessor = model_bundle.get('preprocessor')
        if preprocessor is not None:
            X_sample = preprocessor.transform(X_sample)
        y_pred = model_bundle['model'].predict(X_sample)
        malicious_count = int(np.sum(y_pred == 0))
        benign_count = int(np.sum(y_pred == 1))
        total = int(len(y_pred))
        malicious_ratio = (malicious_count / total) if total else 0.0
        final_label = 'Malicious' if malicious_ratio >= 0.5 else 'Benign'

        if malicious_ratio >= 0.8:
            risk_level = '高风险'
            recommendation = '建议立即隔离相关主机并复核该日志目录。'
        elif malicious_ratio >= 0.5:
            risk_level = '中风险'
            recommendation = '建议尽快做进一步排查，确认是否存在持续异常流量。'
        elif malicious_ratio >= 0.2:
            risk_level = '低风险'
            recommendation = '建议持续观察并结合业务时段做二次确认。'
        else:
            risk_level = '很低'
            recommendation = '当前整体风险较低，建议按周期复检。'

        return render_template(
            'predict.html',
            log_folders=_list_log_folders(),
            preset_log_dir=log_dir_input,
            result={
                'dataset': cfg['label'],
                'best_model': model_bundle.get('model_name', 'ArtifactModel'),
                'log_dir': resolved_log_dir,
                'total_flows': total,
                'malicious_count': malicious_count,
                'benign_count': benign_count,
                'malicious_ratio': malicious_ratio,
                'final_label': final_label,
                'risk_level': risk_level,
                'recommendation': recommendation,
            }
        )
    except Exception as e:
        flash(f'检测失败: {str(e)}')
        return redirect(url_for('predict', log_dir=log_dir_input))
    
 
if __name__ == "__main__":
    app.run(debug=True)#调试模式下运行文件，实时反应结果。仅限测试使用，生产模式下不要使用
    #app.run() #默认运行在5000端口——http://127.0.0.1:5000 app.run(port=自定义端口)
