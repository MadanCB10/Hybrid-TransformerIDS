import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
import xgboost as xgb
from core.config import ModelConfig
from core.preprocessor import Preprocessor
from core.feature_selector import HybridFeatureSelector

config = ModelConfig()
train_df = pd.read_parquet(config.train_path)
test_df = pd.read_parquet(config.test_path)
train_df.columns = train_df.columns.str.strip()
test_df.columns = test_df.columns.str.strip()

# Limit test set to 2000 for speed
test_df = test_df.sample(n=2000, random_state=42).reset_index(drop=True)

preprocessor = Preprocessor(
    target_col=config.target_col,
    attack_cat_col=config.attack_cat_col,
    id_cols=config.id_cols,
    use_smote=config.use_smote
)
X_train_processed, y_train, y_train_attack_cat = preprocessor.fit_transform(train_df)
X_test_processed, y_test, y_test_attack_cat = preprocessor.transform(test_df)

selector = HybridFeatureSelector(num_features=config.num_features)
selector.fit(X_train_processed, y_train)

X_train_selected = selector.transform(X_train_processed)
X_test_selected = selector.transform(X_test_processed)

print("Training multiclass XGBoost on all 10 categories (full 175k dataset)...")
clf = xgb.XGBClassifier(
    n_estimators=100,
    max_depth=6,
    learning_rate=0.1,
    subsample=0.8,
    random_state=42,
    eval_metric="mlogloss"
)
clf.fit(X_train_selected.values, y_train_attack_cat)

# Test presets
presets = {
    "normal": {
        "dur": 0.05, "proto": "tcp", "service": "http", "state": "FIN", "spkts": 6, "dpkts": 4, 
        "sbytes": 420, "dbytes": 280, "rate": 200, "sttl": 31, "dttl": 29, "sload": 8400, 
        "dload": 5600, "sloss": 0, "dloss": 0, "sinpkt": 10, "dinpkt": 12, "sjit": 0.5, 
        "djit": 0.4, "swin": 0, "dwin": 0, "stcpb": 100224, "dtcpb": 200556, "tcprtt": 0.01, 
        "synack": 0.004, "ackdat": 0.006, "smean": 70, "dmean": 70, "trans_depth": 0, 
        "response_body_len": 200, "ct_srv_src": 2, "ct_state_ttl": 0, "ct_dst_ltm": 1, 
        "ct_src_dport_ltm": 1, "ct_dst_sport_ltm": 1, "ct_dst_src_ltm": 1, "is_ftp_login": 0, 
        "ct_ftp_cmd": 0, "ct_flw_http_mthd": 1, "ct_src_ltm": 1, "ct_srv_dst": 1, "is_sm_ips_ports": 0
    },
    "attack_dos": {
        "dur": 4.8, "proto": "tcp", "service": "-", "state": "INT", "spkts": 180, "dpkts": 0, 
        "sbytes": 154000, "dbytes": 0, "rate": 37.5, "sttl": 254, "dttl": 0, "sload": 256666, 
        "dload": 0, "sloss": 9, "dloss": 0, "sinpkt": 26, "dinpkt": 0, "sjit": 15, 
        "djit": 0, "swin": 255, "dwin": 0, "stcpb": 39485720, "dtcpb": 0, "tcprtt": 0.12, 
        "synack": 0.08, "ackdat": 0.04, "smean": 855, "dmean": 0, "trans_depth": 0, 
        "response_body_len": 0, "ct_srv_src": 35, "ct_state_ttl": 4, "ct_dst_ltm": 35, 
        "ct_src_dport_ltm": 35, "ct_dst_sport_ltm": 35, "ct_dst_src_ltm": 35, "is_ftp_login": 0, 
        "ct_ftp_cmd": 0, "ct_flw_http_mthd": 0, "ct_src_ltm": 35, "ct_srv_dst": 35, "is_sm_ips_ports": 0
    },
    "attack_exploit": {
        "dur": 0.95, "proto": "tcp", "service": "ftp", "state": "CON", "spkts": 22, "dpkts": 20, 
        "sbytes": 1840, "dbytes": 1240, "rate": 44.2, "sttl": 62, "dttl": 252, "sload": 15400, 
        "dload": 10400, "sloss": 1, "dloss": 1, "sinpkt": 45, "dinpkt": 47, "sjit": 2.1, 
        "djit": 1.8, "swin": 255, "dwin": 255, "stcpb": 849372, "dtcpb": 938472, "tcprtt": 0.06, 
        "synack": 0.03, "ackdat": 0.03, "smean": 83, "dmean": 62, "trans_depth": 0, 
        "response_body_len": 120, "ct_srv_src": 4, "ct_state_ttl": 1, "ct_dst_ltm": 2, 
        "ct_src_dport_ltm": 1, "ct_dst_sport_ltm": 1, "ct_dst_src_ltm": 2, "is_ftp_login": 1, 
        "ct_ftp_cmd": 1, "ct_flw_http_mthd": 0, "ct_src_ltm": 2, "ct_srv_dst": 4, "is_sm_ips_ports": 0
    }
}

print("\nEvaluating Preset Predictions...")
for name, payload in presets.items():
    df = pd.DataFrame([payload])
    df.columns = df.columns.str.strip()
    for col in preprocessor.num_cols:
        if col not in df.columns:
            df[col] = 0.0
    for col in preprocessor.cat_cols:
        if col not in df.columns:
            df[col] = "-"
            
    X_proc, _, _ = preprocessor.transform(df)
    X_sel = selector.transform(X_proc)
    
    code = int(clf.predict(X_sel.values)[0])
    label = preprocessor.attack_cat_inverse_mapping[code]
    print(f"Preset '{name}' -> Predicted Category: {label}")
