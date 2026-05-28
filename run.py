import os
import argparse
import json
import torch
import numpy as np

from core.config import ModelConfig
from core.data_loader import DataLoader
from core.preprocessor import Preprocessor
from core.feature_selector import HybridFeatureSelector
from core.trainer import HybridTrainer
from core.evaluator import Evaluator
from core.visualiser import Visualiser

def run_pipeline(config_override=None):
    # 1. Setup config
    config = ModelConfig()
    if config_override:
        for k, v in config_override.items():
            setattr(config, k, v)
            
    print("=" * 60)
    print("CNN + Transformer + XGBoost Hybrid IDS Pipeline")
    print("=" * 60)
    print(f"Device: {config.device}")
    print(f"Results Directory: {config.results_dir}")
    
    # 2. Check if data exists; generate if missing
    if not os.path.exists(config.train_path) or not os.path.exists(config.test_path):
        print("Data files not found. Generating sample data...")
        from sample_data.generate_samples import generate_unsw_samples
        generate_unsw_samples(
            os.path.dirname(config.train_path),
            train_filename=os.path.basename(config.train_path),
            test_filename=os.path.basename(config.test_path)
        )
        
    # 3. Load data
    loader = DataLoader(config.train_path, config.test_path)
    train_df, test_df = loader.load_data()
    
    # 4. Preprocess data
    preprocessor = Preprocessor(
        target_col=config.target_col,
        attack_cat_col=config.attack_cat_col,
        id_cols=config.id_cols,
        use_smote=config.use_smote
    )
    X_train_processed, y_train, y_train_attack_cat = preprocessor.fit_transform(train_df)
    X_test_processed, y_test, y_test_attack_cat = preprocessor.transform(test_df)
    
    # Save preprocessor for later prediction use
    preprocessor_path = os.path.join(config.results_dir, "preprocessor.pkl")
    preprocessor.save(preprocessor_path)
    print(f"Preprocessor saved to {preprocessor_path}")
    
    # 5. Feature Selection
    selector = HybridFeatureSelector(num_features=config.num_features)
    selector.fit(X_train_processed, y_train)
    
    # Transform features
    X_train_selected = selector.transform(X_train_processed)
    X_test_selected = selector.transform(X_test_processed)
    
    # Save feature selector
    selector_path = os.path.join(config.results_dir, "feature_selector.pkl")
    selector.save(selector_path)
    print(f"Feature selector saved to {selector_path}")
    
    # Convert DataFrames to numpy arrays for PyTorch / XGBoost compatibility
    X_train_arr = X_train_selected.values
    X_test_arr = X_test_selected.values
    
    # Extract categorical details for Feature Tokenizer (FT-Transformer)
    cat_indices = []
    cat_num_classes = []
    for idx, col in enumerate(selector.selected_features):
        if col in preprocessor.cat_cols:
            cat_indices.append(idx)
            cat_num_classes.append(len(preprocessor.label_mappings[col]) + 1)

    # 6. Model Training
    trainer = HybridTrainer(config)
    trainer.train(
        X_train_arr,
        y_train,
        y_attack_cat=y_train_attack_cat,
        cat_indices=cat_indices,
        cat_num_classes=cat_num_classes
    )
    trainer.save(config.results_dir)
    print(f"Hybrid model weights saved to {config.results_dir}")
    
    # 7. Evaluation & Baseline Comparisons
    evaluator = Evaluator(trainer, config)
    comparisons = evaluator.run_comparisons(X_train_arr, y_train, X_test_arr, y_test)
    
    # Write a quick JSON with feature importance and metadata
    metadata = {
        "selected_features": selector.selected_features,
        "feature_scores": selector.feature_scores,
        "input_dim": int(config.num_features),
        "cat_indices": cat_indices,
        "cat_num_classes": cat_num_classes
    }
    with open(os.path.join(config.results_dir, "metadata.json"), "w") as f:
        json.dump(metadata, f, indent=4)
        
    # 8. Visualisations
    print("Generating visual plots...")
    visualiser = Visualiser(config.results_dir)
    
    # Plot training loss curves
    visualiser.plot_loss_curves(trainer.train_logs)
    
    # Plot confusion matrix for hybrid model
    hybrid_metrics = comparisons["Hybrid_CNN_Transformer_XGBoost"]
    cm_data = hybrid_metrics["confusion_matrix"]
    visualiser.plot_confusion_matrix(cm_data["tn"], cm_data["fp"], cm_data["fn"], cm_data["tp"])
    
    # Plot multi-class confusion matrix
    print("Generating multi-class confusion matrix...")
    binary_preds = trainer.predict(X_test_arr)
    attack_preds = trainer.predict_attack_cat(X_test_arr)
    final_preds = np.where(binary_preds == 0, 0, attack_preds)
    classes = [preprocessor.attack_cat_inverse_mapping[i] for i in range(len(preprocessor.attack_cat_inverse_mapping))]
    visualiser.plot_multiclass_confusion_matrix(y_test_attack_cat, final_preds, classes)
    
    # Plot metrics comparison bar chart
    visualiser.plot_metrics_comparison(comparisons)
    
    # Plot ROC curves
    # We need to gather y_true and probabilities for each model
    roc_data = {}
    
    # For Baselines
    # 1. XGBoost Standalone
    from xgboost import XGBClassifier
    xgb_base = XGBClassifier(eval_metric="logloss", use_label_encoder=False, random_state=42)
    xgb_base.fit(X_train_arr, y_train)
    roc_data["Standalone XGBoost"] = (y_test, xgb_base.predict_proba(X_test_arr)[:, 1])
    
    # 2. Random Forest Standalone
    from sklearn.ensemble import RandomForestClassifier
    rf_base = RandomForestClassifier(n_estimators=50, max_depth=5, random_state=42)
    rf_base.fit(X_train_arr, y_train)
    roc_data["Random Forest"] = (y_test, rf_base.predict_proba(X_test_arr)[:, 1])
    
    # 3. CNN-Transformer Standalone
    trainer.nn_classifier.eval()
    with torch.no_grad():
        X_test_t = torch.tensor(X_test_arr, dtype=torch.float32).to(trainer.device)
        nn_probs = torch.softmax(trainer.nn_classifier(X_test_t), dim=1).cpu().numpy()[:, 1]
    roc_data["Standalone CNN-Transformer"] = (y_test, nn_probs)
    
    # 4. Hybrid
    hybrid_probs = trainer.predict_proba(X_test_arr)[:, 1]
    roc_data["Hybrid CNN+FT-Transformer+XGB (Ours)"] = (y_test, hybrid_probs)
    
    visualiser.plot_roc_curves(roc_data)
    
    print("=" * 60)
    print("Training and evaluation pipeline completed successfully!")
    print("=" * 60)
    return comparisons

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run hybrid model pipeline")
    parser.add_argument("--epochs", type=int, default=15, help="Number of training epochs")
    parser.add_argument("--num-features", type=int, default=30, help="Number of selected features")
    args = parser.parse_args()
    
    run_pipeline({"epochs": args.epochs, "num_features": args.num_features})
