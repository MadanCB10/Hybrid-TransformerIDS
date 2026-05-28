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

def main():
    config = ModelConfig()
    
    # Load models
    preprocessor = Preprocessor.load(os.path.join(config.results_dir, "preprocessor.pkl"))
    selector = HybridFeatureSelector.load(os.path.join(config.results_dir, "feature_selector.pkl"))
    
    with open(os.path.join(config.results_dir, "metadata.json"), "r") as f:
        meta = json.load(f)
    input_dim = meta["input_dim"]
    
    trainer = HybridTrainer(config).load(config.results_dir, input_dim=input_dim)
    
    # Load test data
    test_df = pd.read_parquet(config.test_path)
    test_df.columns = test_df.columns.str.strip()
    
    # Run fully vectorized preprocessing & prediction
    print("Preprocessing full test set...")
    X_proc, y_true, y_true_attacks = preprocessor.transform(test_df)
    X_sel = selector.transform(X_proc)
    
    print("Running batch predictions...")
    probs = trainer.predict_proba(X_sel.values)
    preds = np.argmax(probs, axis=1)
    
    # For rows predicted as attack, predict specific category
    print("Running batch multiclass predictions...")
    attack_preds = trainer.predict_attack_cat(X_sel.values)
    
    # Map predictions back to labels
    pred_labels = []
    for idx, pred in enumerate(preds):
        if pred == 0:
            pred_labels.append("Normal")
        else:
            code = attack_preds[idx]
            label = preprocessor.attack_cat_inverse_mapping.get(code, "Attack")
            if label == "Normal":
                label = "Attack"
            pred_labels.append(label)
            
    # Now find the first correct prediction for each ground truth category
    categories = ['Normal', 'Analysis', 'Backdoor', 'DoS', 'Exploits', 'Fuzzers', 'Generic', 'Reconnaissance', 'Shellcode', 'Worms']
    representatives = {}
    
    for idx in range(len(test_df)):
        actual_label = str(test_df['attack_cat'].values[idx]).strip()
        pred_label = pred_labels[idx]
        
        if pred_label == actual_label and actual_label not in representatives:
            row_dict = test_df.iloc[idx].to_dict()
            # Filter to original features needed for form
            form_values = {}
            for feat in test_df.columns:
                if feat in ['label', 'attack_cat', 'id']:
                    continue
                val = row_dict.get(feat, 0)
                if isinstance(val, (float, np.floating)):
                    form_values[feat] = round(float(val), 6)
                elif isinstance(val, (int, np.integer)):
                    form_values[feat] = int(val)
                else:
                    form_values[feat] = str(val)
            representatives[actual_label] = form_values
            
        if len(representatives) == len(categories):
            break
            
    # Save the presets as a JSON file
    output_path = os.path.join(config.results_dir, "verified_presets.json")
    with open(output_path, "w") as f:
        json.dump(representatives, f, indent=4)
        
    print(f"Vectorized search complete! Saved verified presets to {output_path}")
    print("Found representative presets for:")
    for cat in representatives.keys():
        print(f" - {cat}")

if __name__ == "__main__":
    main()
