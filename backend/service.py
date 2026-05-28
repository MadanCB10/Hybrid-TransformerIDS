import os
import threading
import json
import numpy as np
import pandas as pd
import torch

from core.config import ModelConfig
from core.preprocessor import Preprocessor
from core.feature_selector import HybridFeatureSelector
from core.trainer import HybridTrainer
from run import run_pipeline

class PipelineService:
    def __init__(self):
        self.config = ModelConfig()
        self.status = "idle"  # idle, training, completed, failed
        self.progress_percent = 0
        self.logs = []
        self.error_message = ""
        self.lock = threading.Lock()
        
        # Loaded model attributes
        self.preprocessor = None
        self.feature_selector = None
        self.trainer = None
        
        # Check if pre-trained models exist to load instantly
        self.try_load_existing_models()
        
    def try_load_existing_models(self):
        with self.lock:
            # Check if essential files exist in results_dir
            required_files = [
                "preprocessor.pkl",
                "feature_selector.pkl",
                "encoder.pt",
                "xgb_classifier.pkl",
                "xgb_attack_classifier.pkl",
                "metadata.json",
                "baseline_comparisons.json"
            ]
            
            all_exist = all(
                os.path.exists(os.path.join(self.config.results_dir, f))
                for f in required_files
            )
            
            if all_exist:
                try:
                    print("Pre-trained models detected in results directory. Loading for instant use...")
                    self.logs.append("Pre-trained models loaded successfully from disk.")
                    
                    # Load preprocessor
                    self.preprocessor = Preprocessor.load(
                        os.path.join(self.config.results_dir, "preprocessor.pkl")
                    )
                    
                    # Load feature selector
                    self.feature_selector = HybridFeatureSelector.load(
                        os.path.join(self.config.results_dir, "feature_selector.pkl")
                    )
                    
                    # Load metadata
                    with open(os.path.join(self.config.results_dir, "metadata.json"), "r") as f:
                        meta = json.load(f)
                    input_dim = meta["input_dim"]
                    
                    # Load trainer
                    self.trainer = HybridTrainer(self.config)
                    self.trainer.load(self.config.results_dir, input_dim=input_dim)
                    
                    # Load training logs if they exist
                    logs_path = os.path.join(self.config.results_dir, "training_logs.txt")
                    if os.path.exists(logs_path):
                        with open(logs_path, "r") as log_f:
                            self.logs = log_f.read().splitlines()
                    else:
                        self.logs = ["Pre-trained models loaded successfully from disk."]
                    
                    self.status = "completed"
                    self.progress_percent = 100
                    print("Pre-trained models loaded successfully.")
                except Exception as e:
                    print(f"Failed to load pre-trained models: {e}")
                    self.logs.append(f"Failed to load pre-trained models: {str(e)}")
                    self.status = "idle"
            else:
                self.status = "idle"
                
    def start_training(self):
        with self.lock:
            if self.status == "training":
                return False, "Training is already in progress."
                
            self.status = "training"
            self.progress_percent = 0
            self.logs = ["Initiating training sequence in background thread..."]
            self.error_message = ""
            
        # Start background thread
        thread = threading.Thread(target=self._run_training_job)
        thread.daemon = True
        thread.start()
        return True, "Training started successfully."
        
    def _run_training_job(self):
        def on_log(message):
            with self.lock:
                self.logs.append(message)
                # Increment progress based on pipeline stages in run.py
                if "Loading training data" in message:
                    self.progress_percent = 10
                elif "Applying SMOTE" in message:
                    self.progress_percent = 25
                elif "Running hybrid feature selection" in message:
                    self.progress_percent = 40
                elif "Training CNN+FT-Transformer encoder" in message:
                    self.progress_percent = 55
                elif "Extracting deep feature embeddings" in message:
                    self.progress_percent = 80
                elif "Training XGBoost" in message:
                    self.progress_percent = 90
                elif "Generating visual plots" in message:
                    self.progress_percent = 95
                    
        try:
            # We override epochs to be fast if they are testing, but default configured in ModelConfig
            # We can pass on_log callback
            # Note: We need a small wrapper on run_pipeline or custom execution here to pass on_log
            
            # Let's run training
            on_log("Loading datasets...")
            if not os.path.exists(self.config.train_path) or not os.path.exists(self.config.test_path):
                on_log("Data files not found. Generating sample data...")
                from sample_data.generate_samples import generate_unsw_samples
                generate_unsw_samples(
                    os.path.dirname(self.config.train_path),
                    train_filename=os.path.basename(self.config.train_path),
                    test_filename=os.path.basename(self.config.test_path)
                )
                
            from core.data_loader import DataLoader
            loader = DataLoader(self.config.train_path, self.config.test_path)
            train_df, test_df = loader.load_data()
            
            on_log("Preprocessing and scaling features...")
            preprocessor = Preprocessor(
                target_col=self.config.target_col,
                attack_cat_col=self.config.attack_cat_col,
                id_cols=self.config.id_cols,
                use_smote=self.config.use_smote
            )
            X_train_processed, y_train, y_train_attack_cat = preprocessor.fit_transform(train_df)
            X_test_processed, y_test, y_test_attack_cat = preprocessor.transform(test_df)
            
            preprocessor.save(os.path.join(self.config.results_dir, "preprocessor.pkl"))
            
            on_log("Running hybrid feature selection (Mutual Information + XGBoost)...")
            selector = HybridFeatureSelector(num_features=self.config.num_features)
            selector.fit(X_train_processed, y_train)
            
            X_train_selected = selector.transform(X_train_processed)
            X_test_selected = selector.transform(X_test_processed)
            
            selector.save(os.path.join(self.config.results_dir, "feature_selector.pkl"))
            
            X_train_arr = X_train_selected.values
            X_test_arr = X_test_selected.values
            
            # Extract categorical details for Feature Tokenizer (FT-Transformer)
            cat_indices = []
            cat_num_classes = []
            for idx, col in enumerate(selector.selected_features):
                if col in preprocessor.cat_cols:
                    cat_indices.append(idx)
                    cat_num_classes.append(len(preprocessor.label_mappings[col]) + 1)

            on_log("Training CNN+FT-Transformer encoder...")
            trainer = HybridTrainer(self.config)
            trainer.train(
                X_train_arr,
                y_train,
                y_attack_cat=y_train_attack_cat,
                status_callback=on_log,
                cat_indices=cat_indices,
                cat_num_classes=cat_num_classes
            )
            trainer.save(self.config.results_dir)
            
            on_log("Evaluating model performance & running baseline comparisons...")
            from core.evaluator import Evaluator
            evaluator = Evaluator(trainer, self.config)
            comparisons = evaluator.run_comparisons(X_train_arr, y_train, X_test_arr, y_test)
            
            metadata = {
                "selected_features": selector.selected_features,
                "feature_scores": selector.feature_scores,
                "input_dim": int(self.config.num_features),
                "cat_indices": cat_indices,
                "cat_num_classes": cat_num_classes
            }
            with open(os.path.join(self.config.results_dir, "metadata.json"), "w") as f:
                json.dump(metadata, f, indent=4)
                
            on_log("Generating visual plots (Loss, Confusion Matrix, ROC, Metrics comparison)...")
            from core.visualiser import Visualiser
            visualiser = Visualiser(self.config.results_dir)
            
            visualiser.plot_loss_curves(trainer.train_logs)
            
            hybrid_metrics = comparisons["Hybrid_CNN_Transformer_XGBoost"]
            cm_data = hybrid_metrics["confusion_matrix"]
            visualiser.plot_confusion_matrix(cm_data["tn"], cm_data["fp"], cm_data["fn"], cm_data["tp"])
            
            # Plot multi-class confusion matrix
            on_log("Generating multi-class confusion matrix...")
            binary_preds = trainer.predict(X_test_arr)
            attack_preds = trainer.predict_attack_cat(X_test_arr)
            final_preds = np.where(binary_preds == 0, 0, attack_preds)
            classes = [preprocessor.attack_cat_inverse_mapping[i] for i in range(len(preprocessor.attack_cat_inverse_mapping))]
            visualiser.plot_multiclass_confusion_matrix(y_test_attack_cat, final_preds, classes)
            
            visualiser.plot_metrics_comparison(comparisons)
            
            # ROC Curves data
            roc_data = {}
            from xgboost import XGBClassifier
            xgb_base = XGBClassifier(eval_metric="logloss", use_label_encoder=False, random_state=42)
            xgb_base.fit(X_train_arr, y_train)
            roc_data["Standalone XGBoost"] = (y_test, xgb_base.predict_proba(X_test_arr)[:, 1])
            
            from sklearn.ensemble import RandomForestClassifier
            rf_base = RandomForestClassifier(n_estimators=50, max_depth=5, random_state=42)
            rf_base.fit(X_train_arr, y_train)
            roc_data["Random Forest"] = (y_test, rf_base.predict_proba(X_test_arr)[:, 1])
            
            trainer.nn_classifier.eval()
            with torch.no_grad():
                X_test_t = torch.tensor(X_test_arr, dtype=torch.float32).to(trainer.device)
                nn_probs = torch.softmax(trainer.nn_classifier(X_test_t), dim=1).cpu().numpy()[:, 1]
            roc_data["Standalone CNN-Transformer"] = (y_test, nn_probs)
            
            hybrid_probs = trainer.predict_proba(X_test_arr)[:, 1]
            roc_data["Hybrid CNN+FT-Transformer+XGB (Ours)"] = (y_test, hybrid_probs)
            
            visualiser.plot_roc_curves(roc_data)
            
            # Save instances to service
            with self.lock:
                self.preprocessor = preprocessor
                self.feature_selector = selector
                self.trainer = trainer
                self.status = "completed"
                self.progress_percent = 100
                self.logs.append("Model training job completed successfully.")
                
        except Exception as e:
            with self.lock:
                self.status = "failed"
                self.error_message = str(e)
                self.logs.append(f"CRITICAL ERROR in training: {str(e)}")
                print(f"Error in background training: {e}")
                
    def get_status(self) -> dict:
        with self.lock:
            return {
                "status": self.status,
                "progress_percent": self.progress_percent,
                "logs": self.logs[-30:],  # Return last 30 logs
                "error_message": self.error_message
            }
            
    def get_metrics(self) -> dict:
        comparison_path = os.path.join(self.config.results_dir, "baseline_comparisons.json")
        metadata_path = os.path.join(self.config.results_dir, "metadata.json")
        
        if not os.path.exists(comparison_path):
            return {"error": "No training metrics available. Model must be trained first."}
            
        with open(comparison_path, "r") as f:
            comparisons = json.load(f)
            
        selected_features = []
        feature_scores = {}
        if os.path.exists(metadata_path):
            with open(metadata_path, "r") as f:
                meta = json.load(f)
                selected_features = meta.get("selected_features", [])
                feature_scores = meta.get("feature_scores", {})
                
        return {
            "comparisons": comparisons,
            "selected_features": selected_features,
            "feature_scores": feature_scores
        }
        
    def predict(self, raw_sample: dict) -> dict:
        # Check if model is ready
        if self.status != "completed" or self.trainer is None:
            return {"error": "Model is not loaded or trained yet."}
            
        try:
            print("\n" + "=" * 60, flush=True)
            print("DEBUG: Single Prediction Request Received", flush=True)
            print("=" * 60, flush=True)
            print(f"DEBUG: Raw Sample Input Keys: {list(raw_sample.keys())}", flush=True)
            print(f"DEBUG: Raw Sample Input Values: {raw_sample}", flush=True)
            
            # Convert dictionary into a single-row DataFrame
            # Match schema by putting it into a DataFrame
            df = pd.DataFrame([raw_sample])
            
            # Clean columns
            df.columns = df.columns.str.strip()
            
            # Populate any missing training columns with safe defaults to prevent transform index KeyErrors
            for col in self.preprocessor.num_cols:
                if col not in df.columns:
                    df[col] = 0.0
            for col in self.preprocessor.cat_cols:
                if col not in df.columns:
                    df[col] = "-"
            
            # Ensure target label column is dropped if present
            if self.config.target_col in df.columns:
                df = df.drop(columns=[self.config.target_col], errors="ignore")
            if self.config.attack_cat_col in df.columns:
                df = df.drop(columns=[self.config.attack_cat_col], errors="ignore")
                
            # Preprocess
            X_processed, _, _ = self.preprocessor.transform(df)
            
            # Feature Select
            X_selected = self.feature_selector.transform(X_processed)
            print(f"DEBUG: Selected Feature Columns (Shape: {X_selected.shape}): {X_selected.columns.tolist()}", flush=True)
            print(f"DEBUG: Preprocessed & Scaled Feature Values: {list(X_selected.values[0])}", flush=True)
            
            # Predict
            probs = self.trainer.predict_proba(X_selected.values)[0]
            prediction = int(np.argmax(probs))
            print(f"DEBUG: Binary Class Probabilities - Normal: {probs[0]:.4f}, Attack: {probs[1]:.4f}", flush=True)
            print(f"DEBUG: Binary Class Prediction Index: {prediction}", flush=True)
            
            # Category prediction mapping
            prediction_label = "Normal"
            if prediction == 1:
                try:
                    attack_cat_code = int(self.trainer.predict_attack_cat(X_selected.values)[0])
                    print(f"DEBUG: Multiclass Prediction Category Code: {attack_cat_code}", flush=True)
                    prediction_label = self.preprocessor.attack_cat_inverse_mapping.get(attack_cat_code, "Attack")
                    print(f"DEBUG: Decoded Multiclass Prediction Label: {prediction_label}", flush=True)
                    if prediction_label == "Normal":
                        prediction_label = "Attack" # Avoid conflicting labels
                except Exception as e:
                    print(f"DEBUG: Failed to identify specific category: {e}", flush=True)
                    prediction_label = "Attack"
            else:
                prediction_label = "Normal"
                
            print(f"DEBUG: Final Returned Label: {prediction_label}", flush=True)
            print("=" * 60 + "\n", flush=True)
            
            # Local Explainability calculation
            feature_names = X_selected.columns.tolist()
            feature_values = X_selected.values[0]
            
            explanations = []
            for i, feat in enumerate(feature_names):
                val = float(feature_values[i])
                importance = float(self.feature_selector.feature_scores.get(feat, {}).get("combined_score", 0.1))
                contrib = val * importance
                
                raw_val = df[feat].values[0] if feat in df.columns else 0.0
                if isinstance(raw_val, (np.integer, int, np.int64, np.int32, np.int16, np.int8)):
                    raw_val = int(raw_val)
                elif isinstance(raw_val, (np.floating, float, np.float32, np.float64)):
                    raw_val = float(raw_val)
                else:
                    raw_val = str(raw_val)
                    
                explanations.append({
                    "feature": feat,
                    "value": raw_val,
                    "scaled_value": val,
                    "importance": importance,
                    "contribution": contrib
                })
                
            # Sort by contribution
            if prediction == 1: # Attack
                explanations = sorted(explanations, key=lambda x: x["contribution"], reverse=True)
            else: # Normal
                explanations = sorted(explanations, key=lambda x: x["contribution"], reverse=False)
                
            top_explanations = explanations[:5]
            
            return {
                "prediction": prediction_label,
                "class_index": prediction,
                "confidence": float(probs[prediction]),
                "probabilities": {
                    "Normal": float(probs[0]),
                    "Attack": float(probs[1])
                },
                "explanation": top_explanations
            }
        except Exception as e:
            return {"error": f"Inference failed: {str(e)}"}
            
    def predict_batch(self, raw_samples: list) -> dict:
        if self.status != "completed" or self.trainer is None:
            return {"error": "Model is not loaded or trained yet."}
            
        try:
            df = pd.DataFrame(raw_samples)
            df.columns = df.columns.str.strip()
            
            # Populate any missing training columns with safe defaults to prevent transform index KeyErrors
            for col in self.preprocessor.num_cols:
                if col not in df.columns:
                    df[col] = 0.0
            for col in self.preprocessor.cat_cols:
                if col not in df.columns:
                    df[col] = "-"
            
            actual_labels = None
            if self.config.target_col in df.columns:
                actual_labels = df[self.config.target_col].values.tolist()
                
            # Preprocess
            X_processed, _, _ = self.preprocessor.transform(df)
            
            # Feature Select
            X_selected = self.feature_selector.transform(X_processed)
            
            # Predict
            probs_list = self.trainer.predict_proba(X_selected.values)
            predictions = np.argmax(probs_list, axis=1)
            
            # Secondary multi-class prediction
            attack_cats = []
            if np.any(predictions == 1):
                try:
                    attack_cats = self.trainer.predict_attack_cat(X_selected.values)
                except Exception as e:
                    print(f"Failed to run batch attack classification: {e}")
                    attack_cats = [1] * len(predictions)
            
            results = []
            correct_count = 0
            
            for i, probs in enumerate(probs_list):
                pred_idx = int(predictions[i])
                
                if pred_idx == 1:
                    if len(attack_cats) > i:
                        attack_cat_code = int(attack_cats[i])
                        pred_label = self.preprocessor.attack_cat_inverse_mapping.get(attack_cat_code, "Attack")
                        if pred_label == "Normal":
                            pred_label = "Attack"
                    else:
                        pred_label = "Attack"
                else:
                    pred_label = "Normal"
                    
                conf = float(probs[pred_idx])
                
                result_entry = {
                    "id": raw_samples[i].get("id", i + 1),
                    "prediction": pred_label,
                    "confidence": conf,
                    "probabilities": {
                        "Normal": float(probs[0]),
                        "Attack": float(probs[1])
                    }
                }
                
                if actual_labels is not None:
                    # Strip whitespace if it was string
                    actual_val = df[self.config.target_col].values[i]
                    # Map to binary comparison logic
                    # If actual label represents attack (nonzero or string non-Normal)
                    actual_binary = 1 if actual_val != 0 else 0
                    
                    # For truth comparison, we look at the original attack_cat if present
                    actual_label_str = "Normal"
                    if self.config.attack_cat_col in df.columns:
                        actual_label_str = str(df[self.config.attack_cat_col].values[i]).strip()
                    else:
                        actual_label_str = "Normal" if actual_binary == 0 else "Attack"
                        
                    result_entry["actual"] = actual_label_str
                    # Check if binary prediction matches binary actual, or labels match
                    if (pred_label == "Normal" and actual_label_str == "Normal") or (pred_label != "Normal" and actual_label_str != "Normal"):
                        correct_count += 1
                        
                results.append(result_entry)
                
            summary = {
                "total_samples": len(raw_samples),
                "predictions": results
            }
            
            if actual_labels is not None:
                summary["accuracy"] = float(correct_count / len(raw_samples))
                summary["correct"] = correct_count
                summary["incorrect"] = len(raw_samples) - correct_count
                
            return summary
        except Exception as e:
            return {"error": f"Batch inference failed: {str(e)}"}
