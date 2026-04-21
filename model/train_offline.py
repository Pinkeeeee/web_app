import argparse
import os
import pickle

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.preprocessing import FunctionTransformer
from sklearn.svm import SVC
from xgboost import XGBClassifier

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_ARTIFACT_DIR = os.path.join(APP_DIR, 'model_artifacts')
os.makedirs(MODEL_ARTIFACT_DIR, exist_ok=True)

DATASET_CONFIG = {
   
    'doh': {
        'model_result_path': os.path.join(APP_DIR, 'doh_boruta_model_result.csv'),
        'train_x_path': os.path.join(APP_DIR, 'doh_corr_X.npy'),
        'train_y_path': os.path.join(APP_DIR, 'doh_y.npy'),
    },
}


def _select_best_model_name(model_result_path):
    model_result = pd.read_csv(model_result_path, index_col=0)
    for col in ['accuracy', 'precision', 'f1', 'auc', 'run_time']:
        if col in model_result.columns:
            model_result[col] = pd.to_numeric(model_result[col], errors='coerce').fillna(0)

    score = (
        0.2 * model_result.get('accuracy', 0)
        + 0.4 * model_result.get('precision', 0)
        + 0.2 * model_result.get('f1', 0)
        + 0.2 * model_result.get('auc', 0)
    )
    top_score = score.max()
    top_models = score[score == top_score].index.tolist()
    if len(top_models) == 1:
        return top_models[0]

    # Tie-breaker 1: choose fastest by run_time.
    run_time = model_result.loc[top_models, 'run_time']
    fastest_time = run_time.min()
    fastest_models = run_time[run_time == fastest_time].index.tolist()
    if len(fastest_models) == 1:
        return fastest_models[0]

    # Tie-breaker 2: deterministic lexical order to guarantee uniqueness.
    return sorted(str(m) for m in fastest_models)[0]


def _create_model_by_name(model_name):
    if model_name == 'RF':
        return RandomForestClassifier(n_estimators=100, oob_score=True, random_state=42, n_jobs=-1)
    if model_name == 'XGB':
        return XGBClassifier(eval_metric=['logloss', 'auc', 'error'], max_depth=12, n_jobs=-1)
    if model_name == 'GNB':
        return GaussianNB()
    if model_name == 'SVC':
        return SVC()
    raise ValueError(f'Unsupported model name: {model_name}')


def train_and_save(dataset_key):
    cfg = DATASET_CONFIG[dataset_key]
    for key in ['model_result_path', 'train_x_path', 'train_y_path']:
        if not os.path.exists(cfg[key]):
            raise FileNotFoundError(f'Missing required file for {dataset_key}: {cfg[key]}')

    best_model_name = _select_best_model_name(cfg['model_result_path'])
    model = _create_model_by_name(best_model_name)

    X_train = np.load(cfg['train_x_path'])
    y_train = np.load(cfg['train_y_path'])

    # Keep the current feature space unchanged, while still persisting a
    # preprocessing object for consistent predict-time transform flow.
    preprocessor = FunctionTransformer(validate=False)
    X_train_transformed = preprocessor.transform(X_train)

    model.fit(X_train_transformed, y_train)

    artifact = {
        'dataset': dataset_key,
        'model_name': best_model_name,
        'model': model,
        'preprocessor': preprocessor,
        'feature_count': int(X_train.shape[1]),
    }

    artifact_path = os.path.join(MODEL_ARTIFACT_DIR, f'{dataset_key}_artifact.pkl')
    with open(artifact_path, 'wb') as f:
        pickle.dump(artifact, f)

    print(f'[{dataset_key}] trained model: {best_model_name}')
    print(f'[{dataset_key}] feature_count: {X_train.shape[1]}')
    print(f'[{dataset_key}] artifact saved: {artifact_path}')


def main():
    parser = argparse.ArgumentParser(description='Train offline model artifacts for prediction.')
    parser.add_argument(
        '--dataset',
        default='doh',
        choices=['doh'],
        help='Dataset to train: doh',
    )
    args = parser.parse_args()

    train_and_save(args.dataset)


if __name__ == '__main__':
    main()
