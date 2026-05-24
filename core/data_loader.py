import os
import pandas as pd

class DataLoader:
    def __init__(self, train_path: str, test_path: str):
        self.train_path = train_path
        self.test_path = test_path
        
    def load_data(self):
        if not os.path.exists(self.train_path):
            raise FileNotFoundError(f"Training data not found at {self.train_path}")
        if not os.path.exists(self.test_path):
            raise FileNotFoundError(f"Testing data not found at {self.test_path}")
            
        print(f"Loading training data from {self.train_path}...")
        if self.train_path.endswith('.parquet'):
            train_df = pd.read_parquet(self.train_path)
        else:
            train_df = pd.read_csv(self.train_path)
        print(f"Loaded training set: {train_df.shape}")
        
        print(f"Loading testing data from {self.test_path}...")
        if self.test_path.endswith('.parquet'):
            test_df = pd.read_parquet(self.test_path)
        else:
            test_df = pd.read_csv(self.test_path)
        print(f"Loaded testing set: {test_df.shape}")
        
        # Clean column whitespace
        train_df.columns = train_df.columns.str.strip()
        test_df.columns = test_df.columns.str.strip()
        
        # Downsample if too large to ensure fast training and quick REST API responsiveness
        if len(train_df) > 10000:
            print(f"Downsampling training set from {len(train_df)} to 10000 rows for fast training...")
            train_df = train_df.sample(n=10000, random_state=42).reset_index(drop=True)
            
        if len(test_df) > 5000:
            print(f"Downsampling testing set from {len(test_df)} to 5000 rows for fast evaluation...")
            test_df = test_df.sample(n=5000, random_state=42).reset_index(drop=True)
            
        return train_df, test_df
