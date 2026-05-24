import numpy as np
import pandas as pd
from sklearn.feature_selection import mutual_info_classif
from xgboost import XGBClassifier
import pickle

class HybridFeatureSelector:
    def __init__(self, num_features: int = 30):
        self.num_features = num_features
        self.selected_features = []
        self.feature_scores = {}
        
    def fit(self, X: pd.DataFrame, y: np.ndarray):
        print(f"Running hybrid feature selection (Mutual Information + XGBoost) for top {self.num_features} features...")
        
        # 1. Mutual Information (MI)
        # We compute MI. Note: cat columns should ideally be handled properly, but MI on label encoded features works fine.
        mi_scores = mutual_info_classif(X, y, random_state=42)
        mi_scores_norm = (mi_scores - mi_scores.min()) / (mi_scores.max() - mi_scores.min() + 1e-9)
        
        # 2. XGBoost Feature Importance
        xgb = XGBClassifier(n_estimators=50, max_depth=4, random_state=42, eval_metric="logloss")
        xgb.fit(X, y)
        xgb_importances = xgb.feature_importances_
        xgb_importances_norm = (xgb_importances - xgb_importances.min()) / (xgb_importances.max() - xgb_importances.min() + 1e-9)
        
        # 3. Combine scores (Average)
        combined_scores = (mi_scores_norm + xgb_importances_norm) / 2.0
        
        # Map back to features
        feature_names = X.columns.tolist()
        self.feature_scores = {
            name: {
                "mi_score": float(mi_scores[i]),
                "xgb_score": float(xgb_importances[i]),
                "combined_score": float(combined_scores[i])
            }
            for i, name in enumerate(feature_names)
        }
        
        # Sort and select top N
        sorted_features = sorted(self.feature_scores.items(), key=lambda item: item[1]["combined_score"], reverse=True)
        self.selected_features = [item[0] for item in sorted_features[:self.num_features]]
        
        print(f"Feature selection complete. Selected {len(self.selected_features)} features.")
        print(f"Top 5 features: {self.selected_features[:5]}")
        return self
        
    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        # Check if selected_features is empty
        if not self.selected_features:
            raise ValueError("Selector has not been fitted yet.")
        return X[self.selected_features]
        
    def save(self, path):
        with open(path, "wb") as f:
            pickle.dump(self, f)
            
    @staticmethod
    def load(path):
        with open(path, "rb") as f:
            return pickle.load(f)
