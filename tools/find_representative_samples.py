import os
import sys
# Ensure project root is in python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
import numpy as np
import pickle
import torch
import json
from core.config import ModelConfig
from core.preprocessor import Preprocessor
from core.feature_selector import HybridFeatureSelector
from core.trainer import HybridTrainer

config = ModelConfig()

# Load models
preprocessor = Preprocessor.load(os.path.join(config.results_dir, "preprocessor.pkl"))
selector = HybridFeatureSelector.load(os.path.join(config.results_dir, "feature_selector.pkl"))
with open(os.path.join(config.results_dir, "metadata.json"), "r") as f:
    meta = json.load(f)
input_dim = meta["input_dim"]
# Load trainer
trainer = HybridTrainer(config).load(config.results_dir, input_dim=input_dim)

# Load test data
test_df = pd.read_parquet(config.test_path)
test_df.columns = test_df.columns.str.strip()

# We only care about the selected features and attack_cat/label
selected_feats = selector.selected_features

# Evaluate the test set to find correctly predicted samples
X_proc, y_true, y_true_attacks = preprocessor.transform(test_df)
X_sel = selector.transform(X_proc)

# Predict binary
with torch.no_grad():
    t_t = torch.tensor(X_sel.values, dtype=torch.float32)
    embeddings = trainer.encoder(t_t).numpy()
bin_preds = trainer.xgb_classifier.predict(embeddings)

# Predict multiclass attack category
from backend.service import PipelineService
service = PipelineService()

representatives = {}
categories = ['Normal', 'Analysis', 'Backdoor', 'DoS', 'Exploits', 'Fuzzers', 'Generic', 'Reconnaissance', 'Shellcode', 'Worms']

for idx in range(len(test_df)):
    row_df = test_df.iloc[idx:idx+1]
    raw_sample = row_df.to_dict(orient="records")[0]
    
    # Run prediction
    res = service.predict(raw_sample)
    pred_label = res.get("prediction")
    actual_label = str(raw_sample.get("attack_cat", "")).strip()
    
    if pred_label == actual_label and actual_label not in representatives:
        # Extract only the features present in the form (selected features)
        form_values = {}
        for feat in selected_feats:
            val = raw_sample.get(feat, 0)
            # Format nicely
            if isinstance(val, float):
                form_values[feat] = round(val, 5)
            else:
                form_values[feat] = val
        representatives[actual_label] = form_values
        
    if len(representatives) == len(categories):
        break

print("\n" + "="*60)
print("REPRESENTATIVE VALUES FOR MANUAL ENTRY")
print("="*60)
for cat in categories:
    print(f"\nCategory: {cat.upper()}")
    vals = representatives.get(cat)
    if vals:
        for k, v in vals.items():
            print(f"  {k}: {v}")
    else:
        print("  (No direct matching record found in current random slice)")
