import os
import re

filepath = '/home/haha/code/Graduate_Design/web_app/app.py'
with open(filepath, 'r') as f:
    content = f.read()

# 1. Remove paths
content = re.sub(r'CTU13_CORR_FEATURES_PATH.*?\n', '', content)
content = re.sub(r'CTU13_CORR_X_PATH.*?\n', '', content)
content = re.sub(r'CTU13_Y_PATH.*?\n', '', content)
content = re.sub(r'CTU13_CORR_HEATMAP_PATH.*?\n', '', content)
content = re.sub(r'CTU13_BORUTA_FEATURES_PATH.*?\n', '', content)
content = re.sub(r'CTU13_BORUTA_X_PATH.*?\n', '', content)
content = re.sub(r'CTU13_BORUTA_MODEL_RESULT_PATH.*?\n', '', content)

# 2. Remove from config
config_str_old = """_DATASET_CONFIG = {
    'ctu13': {
        'label': 'CTU-13',
        'model_result_path': CTU13_BORUTA_MODEL_RESULT_PATH,
        'train_x_path': CTU13_BORUTA_X_PATH,
        'train_y_path': CTU13_Y_PATH,
        'selected_features_path': CTU13_BORUTA_FEATURES_PATH,
    },
    'doh': {
        'label': 'DOH',
        'model_result_path': DOH_BORUTA_MODEL_RESULT_PATH,
        'train_x_path': DOH_CORR_X_PATH,
        'train_y_path': DOH_Y_PATH,
        'selected_features_path': DOH_CORR_FEATURES_PATH,
    }
}"""
config_str_new = """_DATASET_CONFIG = {
    'doh': {
        'label': 'DOH',
        'model_result_path': DOH_BORUTA_MODEL_RESULT_PATH,
        'train_x_path': DOH_CORR_X_PATH,
        'train_y_path': DOH_Y_PATH,
        'selected_features_path': DOH_CORR_FEATURES_PATH,
    }
}"""
content = content.replace(config_str_old, config_str_new)

# 3. Remove functions: data_ctu13_show to right before data_doh_show
import ast
import astunparse

# actually regex might be easier for large block
# find def data_ctu13_show() up to def data_doh_show()
pattern_func = r'@app\.route\(\'/data_show/ctu-13\'\).*?(?=@app\.route\(\'/data_show/DOH\'\))'
content = re.sub(pattern_func, '', content, flags=re.DOTALL)

with open(filepath, 'w') as f:
    f.write(content)
