import os
import pandas as pd
import numpy as np

def generate_unsw_samples(output_dir, num_train=1000, num_test=400, train_filename='UNSW_NB15_training-set.parquet', test_filename='UNSW_NB15_testing-set.parquet'):
    os.makedirs(output_dir, exist_ok=True)
    
    np.random.seed(42)
    
    # Columns matching UNSW-NB15 typical feature set
    # We include a mix of numeric and categoricals
    categoricals = {
        'proto': ['tcp', 'udp', 'unas', 'arp', 'ospf'],
        'service': ['-', 'dns', 'http', 'ftp', 'smtp', 'ssh'],
        'state': ['FIN', 'INT', 'CON', 'REQ', 'RST']
    }
    
    def make_dataset(n_samples):
        data = {}
        # Generate target first to correlate features
        label = np.random.choice([0, 1], size=n_samples, p=[0.7, 0.3])
        data['label'] = label
        
        # Attack categories
        attack_cats = []
        for l in label:
            if l == 0:
                attack_cats.append('Normal')
            else:
                attack_cats.append(np.random.choice([
                    'Generic', 'Exploits', 'Fuzzers', 'DoS', 'Reconnaissance', 'Analysis'
                ]))
        data['attack_cat'] = attack_cats
        
        # Numeric features with correlation to label
        # Attacks generally have higher sbytes, dbytes, rate, load, etc.
        data['dur'] = np.where(label == 1, np.random.exponential(2.0, n_samples), np.random.exponential(0.5, n_samples))
        data['spkts'] = np.where(label == 1, np.random.randint(10, 200, n_samples), np.random.randint(2, 50, n_samples))
        data['dpkts'] = np.where(label == 1, np.random.randint(5, 150, n_samples), np.random.randint(1, 60, n_samples))
        data['sbytes'] = data['spkts'] * np.random.randint(60, 1000, n_samples)
        data['dbytes'] = data['dpkts'] * np.random.randint(60, 1000, n_samples)
        data['rate'] = np.where(label == 1, np.random.uniform(100, 50000, n_samples), np.random.uniform(10, 1000, n_samples))
        data['sttl'] = np.where(label == 1, np.random.choice([62, 254], n_samples), np.random.choice([31, 254], n_samples))
        data['dttl'] = np.where(label == 1, np.random.choice([0, 252], n_samples), np.random.choice([29, 252], n_samples))
        data['sload'] = data['sbytes'] / (data['dur'] + 0.001)
        data['dload'] = data['dbytes'] / (data['dur'] + 0.001)
        data['sloss'] = (data['spkts'] * 0.05).astype(int)
        data['dloss'] = (data['dpkts'] * 0.05).astype(int)
        data['sinpkt'] = np.random.uniform(0, 100, n_samples)
        data['dinpkt'] = np.random.uniform(0, 100, n_samples)
        data['sjit'] = np.random.uniform(0, 50, n_samples)
        data['djit'] = np.random.uniform(0, 50, n_samples)
        data['swin'] = np.where(label == 1, 255, 0)
        data['stcpb'] = np.random.randint(0, 10**8, n_samples)
        data['dtcpb'] = np.random.randint(0, 10**8, n_samples)
        data['dwin'] = np.where(label == 1, 255, 0)
        data['tcprtt'] = np.random.uniform(0, 0.5, n_samples)
        data['synack'] = np.random.uniform(0, 0.25, n_samples)
        data['ackdat'] = np.random.uniform(0, 0.25, n_samples)
        data['smean'] = data['sbytes'] / data['spkts']
        data['dmean'] = data['dbytes'] / np.maximum(data['dpkts'], 1)
        data['trans_depth'] = np.random.randint(0, 3, n_samples)
        data['response_body_len'] = np.random.randint(0, 1000, n_samples)
        data['ct_srv_src'] = np.random.randint(1, 40, n_samples)
        data['ct_state_ttl'] = np.random.randint(0, 6, n_samples)
        data['ct_dst_ltm'] = np.random.randint(1, 40, n_samples)
        data['ct_src_dport_ltm'] = np.random.randint(1, 40, n_samples)
        data['ct_dst_sport_ltm'] = np.random.randint(1, 40, n_samples)
        data['ct_dst_src_ltm'] = np.random.randint(1, 40, n_samples)
        data['is_ftp_login'] = np.random.choice([0, 1], n_samples, p=[0.95, 0.05])
        data['ct_ftp_cmd'] = np.random.randint(0, 5, n_samples)
        data['ct_flw_http_mthd'] = np.random.randint(0, 5, n_samples)
        data['ct_src_ltm'] = np.random.randint(1, 40, n_samples)
        data['ct_srv_dst'] = np.random.randint(1, 40, n_samples)
        data['is_sm_ips_ports'] = np.random.choice([0, 1], n_samples, p=[0.98, 0.02])
        
        # ID column (optional, typical in datasets)
        data['id'] = np.arange(1, n_samples + 1)
        
        # Categoricals
        for col, vals in categoricals.items():
            # Attacks might have a slightly different distribution
            data[col] = np.random.choice(vals, size=n_samples)
            
        df = pd.DataFrame(data)
        
        # Reorder columns slightly to put ID first, then categoricals, then numerics, then attack_cat, then label
        cols = ['id'] + list(categoricals.keys()) + [c for c in df.columns if c not in list(categoricals.keys()) + ['id', 'attack_cat', 'label']] + ['attack_cat', 'label']
        return df[cols]

    train_df = make_dataset(num_train)
    test_df = make_dataset(num_test)
    
    train_path = os.path.join(output_dir, train_filename)
    test_path = os.path.join(output_dir, test_filename)
    
    if train_path.endswith('.parquet'):
        train_df.to_parquet(train_path, index=False)
    else:
        train_df.to_csv(train_path, index=False)
        
    if test_path.endswith('.parquet'):
        test_df.to_parquet(test_path, index=False)
    else:
        test_df.to_csv(test_path, index=False)
    
    print(f"Generated synthetic training set: {train_path} ({num_train} rows)")
    print(f"Generated synthetic testing set: {test_path} ({num_test} rows)")

if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    generate_unsw_samples(os.path.join(base_dir, 'sample_data'))
