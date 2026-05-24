import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.neighbors import NearestNeighbors
import os

class SMOTE:
    def __init__(self, k_neighbors=5, random_state=42):
        self.k_neighbors = k_neighbors
        self.random_state = random_state
        
    def fit_resample(self, X, y, y_aux=None):
        np.random.seed(self.random_state)
        
        # Convert X to numpy if it's a DataFrame
        is_df = isinstance(X, pd.DataFrame)
        X_arr = X.values if is_df else np.array(X)
        y_arr = np.array(y)
        if y_aux is not None:
            y_aux_arr = np.array(y_aux)
        else:
            y_aux_arr = None
            
        classes, counts = np.unique(y_arr, return_counts=True)
        if len(classes) < 2:
            return (X, y, y_aux) if y_aux is not None else (X, y)
            
        minority_class = classes[np.argmin(counts)]
        majority_class = classes[np.argmax(counts)]
        
        minority_idx = np.where(y_arr == minority_class)[0]
        majority_idx = np.where(y_arr == majority_class)[0]
        
        X_min = X_arr[minority_idx]
        X_maj = X_arr[majority_idx]
        
        num_to_add = len(X_maj) - len(X_min)
        if num_to_add <= 0:
            return (X, y, y_aux) if y_aux is not None else (X, y)
            
        # Fit Nearest Neighbors on minority samples
        # Ensure k_neighbors is not larger than minority sample size - 1
        k = min(self.k_neighbors, len(X_min) - 1)
        if k < 1:
            # Fallback to random oversampling if too few samples
            extra_idx = np.random.choice(len(X_min), size=num_to_add, replace=True)
            X_synth = X_min[extra_idx]
            if y_aux_arr is not None:
                y_aux_synth = y_aux_arr[minority_idx[extra_idx]]
        else:
            nn = NearestNeighbors(n_neighbors=k + 1)
            nn.fit(X_min)
            # Find neighbors for all minority samples
            neighbors = nn.kneighbors(X_min, return_distance=False)
            
            synthetic_samples = []
            synthetic_aux = []
            for _ in range(num_to_add):
                # Choose random minority sample
                idx = np.random.randint(0, len(X_min))
                # Choose one of its k nearest neighbors (excluding itself at index 0)
                neighbor_idx = np.random.choice(neighbors[idx][1:])
                # Interpolate
                diff = X_min[neighbor_idx] - X_min[idx]
                lambda_val = np.random.rand()
                synth = X_min[idx] + lambda_val * diff
                synthetic_samples.append(synth)
                if y_aux_arr is not None:
                    synthetic_aux.append(y_aux_arr[minority_idx[idx]])
                    
            X_synth = np.array(synthetic_samples)
            if y_aux_arr is not None:
                y_aux_synth = np.array(synthetic_aux)
                
        X_resampled = np.vstack([X_arr, X_synth])
        y_resampled = np.concatenate([y_arr, np.full(num_to_add, minority_class)])
        
        if y_aux_arr is not None:
            y_aux_resampled = np.concatenate([y_aux_arr, y_aux_synth])
            
        if is_df:
            X_res_df = pd.DataFrame(X_resampled, columns=X.columns)
            return (X_res_df, y_resampled, y_aux_resampled) if y_aux is not None else (X_res_df, y_resampled)
        else:
            return (X_resampled, y_resampled, y_aux_resampled) if y_aux is not None else (X_resampled, y_resampled)

class Preprocessor:
    def __init__(self, target_col: str = "label", attack_cat_col: str = "attack_cat", id_cols: list = None, use_smote: bool = True):
        self.target_col = target_col
        self.attack_cat_col = attack_cat_col
        self.id_cols = id_cols if id_cols is not None else ["id"]
        self.use_smote = use_smote
        
        self.num_imputer = SimpleImputer(strategy="median")
        self.cat_imputer = SimpleImputer(strategy="most_frequent")
        self.scaler = StandardScaler()
        
        self.cat_cols = []
        self.num_cols = []
        self.label_mappings = {}  # Store encoding maps for each categorical feature
        
    def fit_transform(self, train_df: pd.DataFrame):
        df = train_df.copy()
        
        # Identify labels
        y = df[self.target_col].values
        
        # Extract attack_cat labels
        attack_cats = None
        if self.attack_cat_col in df.columns:
            if df[self.attack_cat_col].dtype == object or isinstance(df[self.attack_cat_col].dtype, pd.CategoricalDtype):
                df[self.attack_cat_col] = df[self.attack_cat_col].astype(str).str.strip()
            attack_cats = df[self.attack_cat_col].values
            
        if attack_cats is not None:
            unique_attacks = sorted(np.unique(attack_cats))
            if 'Normal' in unique_attacks:
                unique_attacks.remove('Normal')
                unique_attacks = ['Normal'] + unique_attacks
            self.attack_cat_mapping = {val: i for i, val in enumerate(unique_attacks)}
            self.attack_cat_inverse_mapping = {i: val for i, val in enumerate(unique_attacks)}
            attack_cats_encoded = np.array([self.attack_cat_mapping[val] for val in attack_cats], dtype=int)
        else:
            self.attack_cat_mapping = {}
            self.attack_cat_inverse_mapping = {}
            attack_cats_encoded = None
            
        # Drop identifiers, labels, and auxiliary targets
        cols_to_drop = self.id_cols + [self.target_col]
        if self.attack_cat_col in df.columns:
            cols_to_drop.append(self.attack_cat_col)
            
        X = df.drop(columns=cols_to_drop, errors="ignore")
        
        # Identify categorical and numeric columns
        self.cat_cols = X.select_dtypes(include=["object", "category"]).columns.tolist()
        self.num_cols = X.select_dtypes(exclude=["object", "category"]).columns.tolist()
        
        # Process categoricals
        X_cat = X[self.cat_cols].copy()
        if len(self.cat_cols) > 0:
            X_cat_imputed = self.cat_imputer.fit_transform(X_cat)
            X_cat = pd.DataFrame(X_cat_imputed, columns=self.cat_cols)
            
            # Label encoding with safety for unseen classes
            for col in self.cat_cols:
                unique_vals = X_cat[col].unique().tolist()
                # Map value to index 0..N-1, reserve N for unseen classes
                mapping = {val: i for i, val in enumerate(unique_vals)}
                self.label_mappings[col] = mapping
                X_cat[col] = X_cat[col].map(mapping).astype(int)
        
        # Process numerics
        X_num = X[self.num_cols].copy()
        if len(self.num_cols) > 0:
            X_num_imputed = self.num_imputer.fit_transform(X_num)
            X_num_scaled = self.scaler.fit_transform(X_num_imputed)
            X_num = pd.DataFrame(X_num_scaled, columns=self.num_cols)
            
        # Recombine
        X_processed = pd.concat([X_num, X_cat], axis=1)
        
        # Apply SMOTE if enabled
        if self.use_smote:
            print("Applying SMOTE to balance classes in training split...")
            smote = SMOTE(random_state=42)
            if attack_cats_encoded is not None:
                X_res, y_res, y_aux_res = smote.fit_resample(X_processed, y, attack_cats_encoded)
                print(f"Dataset balanced from {np.bincount(y)} to {np.bincount(y_res)}")
                return X_res, y_res, y_aux_res
            else:
                X_res, y_res = smote.fit_resample(X_processed, y)
                print(f"Dataset balanced from {np.bincount(y)} to {np.bincount(y_res)}")
                return X_res, y_res, None
            
        return X_processed, y, attack_cats_encoded
        
    def transform(self, test_df: pd.DataFrame):
        df = test_df.copy()
        
        # Save labels if present
        y = None
        if self.target_col in df.columns:
            y = df[self.target_col].values
            
        attack_cats_encoded = None
        if self.attack_cat_col in df.columns:
            if df[self.attack_cat_col].dtype == object or isinstance(df[self.attack_cat_col].dtype, pd.CategoricalDtype):
                df[self.attack_cat_col] = df[self.attack_cat_col].astype(str).str.strip()
            normal_code = self.attack_cat_mapping.get('Normal', 0)
            attack_cats_encoded = np.array([self.attack_cat_mapping.get(val, normal_code) for val in df[self.attack_cat_col].values], dtype=int)
            
        cols_to_drop = self.id_cols + [self.target_col]
        if self.attack_cat_col in df.columns:
            cols_to_drop.append(self.attack_cat_col)
            
        X = df.drop(columns=cols_to_drop, errors="ignore")
        
        # Process categoricals
        X_cat = X[self.cat_cols].copy()
        if len(self.cat_cols) > 0:
            X_cat_imputed = self.cat_imputer.transform(X_cat)
            X_cat = pd.DataFrame(X_cat_imputed, columns=self.cat_cols)
            
            for col in self.cat_cols:
                mapping = self.label_mappings[col]
                unseen_val_code = len(mapping)
                # Map known classes, use unseen_val_code for unknown
                X_cat[col] = X_cat[col].apply(lambda val: mapping.get(val, unseen_val_code)).astype(int)
                
        # Process numerics
        X_num = X[self.num_cols].copy()
        if len(self.num_cols) > 0:
            X_num_imputed = self.num_imputer.transform(X_num)
            X_num_scaled = self.scaler.transform(X_num_imputed)
            X_num = pd.DataFrame(X_num_scaled, columns=self.num_cols)
            
        # Recombine
        X_processed = pd.concat([X_num, X_cat], axis=1)
        return X_processed, y, attack_cats_encoded
        
    def save(self, path):
        import pickle
        with open(path, "wb") as f:
            pickle.dump(self, f)
            
    @staticmethod
    def load(path):
        import pickle
        with open(path, "rb") as f:
            return pickle.load(f)
