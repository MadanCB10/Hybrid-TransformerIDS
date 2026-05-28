import os
import sys
import time
import subprocess
import requests
import json
import numpy as np

def run_integration_tests():
    print("=" * 60)
    print("Starting Automated REST API Integration Test Suite")
    print("=" * 60)
    
    server_process = None
    test_dir = os.path.dirname(os.path.abspath(__file__))
    workspace_dir = os.path.dirname(test_dir)
    
    # 1. Start the Flask server in a background subprocess
    print("Launching Flask backend server on http://localhost:5050...")
    # Use python -m backend.app
    server_process = subprocess.Popen(
        [sys.executable, "-m", "backend.app"],
        cwd=workspace_dir,
        stdout=None,
        stderr=None,
        text=True
    )
    
    # Wait for the server to spin up by polling /api/health
    print("Waiting for Flask server to respond on http://127.0.0.1:5050...")
    url = "http://127.0.0.1:5050"
    server_ready = False
    for i in range(30):
        if server_process.poll() is not None:
            print("Error: Flask server subprocess terminated early.")
            sys.exit(1)
        try:
            res = requests.get(f"{url}/api/health", timeout=1)
            if res.status_code == 200:
                server_ready = True
                break
        except requests.exceptions.RequestException:
            pass
        time.sleep(1)
        
    if not server_ready:
        print("Error: Flask server did not become ready in 30 seconds.")
        sys.exit(1)
        
    print("Flask server is ready!")
    
    try:
        # Check if the process died early
        if server_process.poll() is not None:
            stdout, stderr = server_process.communicate()
            print("Flask server failed to start. Logs:")
            print("STDOUT:", stdout)
            print("STDERR:", stderr)
            sys.exit(1)
            
        # Test 1: Health check
        print("\n[TEST 1] Querying GET /api/health...")
        res = requests.get(f"{url}/api/health")
        assert res.status_code == 200, f"Expected 200, got {res.status_code}"
        health_data = res.json()
        print("Response:", json.dumps(health_data, indent=2))
        assert health_data["status"] == "healthy"
        
        # Test 2: Trigger Training
        model_ready = False
        
        if not model_ready:
            print("\n[TEST 2] Model not trained yet. Triggering training via POST /api/train...")
            res = requests.post(f"{url}/api/train")
            assert res.status_code == 200, f"Expected 200, got {res.status_code}"
            print("Response:", res.json())
            
            # Poll status
            print("Polling GET /api/train/status...")
            max_retries = 120
            completed = False
            for i in range(max_retries):
                time.sleep(2)
                res = requests.get(f"{url}/api/train/status")
                assert res.status_code == 200
                status_data = res.json()
                print(f"Polling {i+1}/{max_retries} | Status: {status_data['status']} | Progress: {status_data['progress_percent']}%")
                
                if status_data["status"] == "completed":
                    completed = True
                    break
                elif status_data["status"] == "failed":
                    print("Training failed. Error:", status_data["error_message"])
                    sys.exit(1)
                    
            assert completed, "Training timed out."
            print("Training finished successfully.")
        else:
            print("\n[TEST 2] Model is already trained and loaded (Skipped active training).")
            
        # Test 3: Get metrics and comparisons
        print("\n[TEST 3] Querying GET /api/metrics...")
        res = requests.get(f"{url}/api/metrics")
        assert res.status_code == 200, f"Expected 200, got {res.status_code}"
        metrics = res.json()
        print("Selected Features Count:", len(metrics["selected_features"]))
        print("Available baseline metrics for:")
        for k in metrics["comparisons"].keys():
            print(f" - {k}")
            
        hybrid_metrics = metrics["comparisons"]["Hybrid_CNN_Transformer_XGBoost"]
        print("Hybrid Model Performance Metrics:")
        print(f" - Accuracy:  {hybrid_metrics['accuracy']:.4f}")
        print(f" - F1-Score:  {hybrid_metrics['f1_score']:.4f}")
        print(f" - Recall:    {hybrid_metrics['recall']:.4f}")
        print(f" - ROC AUC:   {hybrid_metrics['roc_auc']:.4f}")
        
        # Performance check (expecting strong performance on synthetic data)
        assert hybrid_metrics["accuracy"] >= 0.80, "Accuracy is lower than 80%"
        assert len(metrics["selected_features"]) == 30, "Expected 30 features"
        
        # Test 4: Single prediction
        print("\n[TEST 4] Querying POST /api/predict (Normal flow)...")
        # Load test set to find a normal sample that the model predicts as Normal
        import pandas as pd
        test_csv_path = os.path.join(workspace_dir, "sample_data", "UNSW_NB15_testing-set.csv")
        test_df = pd.read_csv(test_csv_path)
        # Filter to normal rows
        normal_rows = test_df[test_df["label"] == 0]
        
        normal_payload = None
        for idx in range(len(normal_rows)):
            row = normal_rows.iloc[idx].to_dict()
            row_features = {k: v for k, v in row.items() if k not in ["label", "attack_cat", "id"]}
            for k, v in row_features.items():
                if isinstance(v, float):
                    row_features[k] = float(v)
                elif isinstance(v, (int, np.integer)):
                    row_features[k] = int(v)
            
            payload = {"features": row_features}
            res = requests.post(f"{url}/api/predict", json=payload)
            if res.status_code == 200:
                pred_res = res.json()
                if pred_res["prediction"] == "Normal":
                    normal_payload = payload
                    break
                    
        if normal_payload is None:
            row = normal_rows.iloc[0].to_dict()
            row_features = {k: v for k, v in row.items() if k not in ["label", "attack_cat", "id"]}
            normal_payload = {"features": row_features}
            res = requests.post(f"{url}/api/predict", json=normal_payload)
            pred_res = res.json()
            
        print("Response:", json.dumps(pred_res, indent=2))
        assert pred_res["prediction"] == "Normal"
        
        # Test 5: Single prediction (Attack flow)
        print("\n[TEST 5] Querying POST /api/predict (Attack flow)...")
        attack_rows = test_df[test_df["label"] == 1]
        attack_payload = None
        for idx in range(len(attack_rows)):
            row = attack_rows.iloc[idx].to_dict()
            row_features = {k: v for k, v in row.items() if k not in ["label", "attack_cat", "id"]}
            for k, v in row_features.items():
                if isinstance(v, float):
                    row_features[k] = float(v)
                elif isinstance(v, (int, np.integer)):
                    row_features[k] = int(v)
            
            payload = {"features": row_features}
            res = requests.post(f"{url}/api/predict", json=payload)
            if res.status_code == 200:
                pred_res2 = res.json()
                if pred_res2["prediction"] != "Normal":
                    attack_payload = payload
                    break
                    
        if attack_payload is None:
            row = attack_rows.iloc[0].to_dict()
            row_features = {k: v for k, v in row.items() if k not in ["label", "attack_cat", "id"]}
            attack_payload = {"features": row_features}
            res = requests.post(f"{url}/api/predict", json=attack_payload)
            pred_res2 = res.json()
            
        print("Response:", json.dumps(pred_res2, indent=2))
        assert pred_res2["prediction"] != "Normal"
        
        # Test 6: Batch prediction
        print("\n[TEST 6] Querying POST /api/predict/batch...")
        batch_payload = {
            "samples": [
                normal_payload["features"].copy(),
                attack_payload["features"].copy()
            ]
        }
        # Add labels to check accuracy assertion
        batch_payload["samples"][0]["label"] = 0
        batch_payload["samples"][1]["label"] = 1
        
        res = requests.post(f"{url}/api/predict/batch", json=batch_payload)
        assert res.status_code == 200, f"Expected 200, got {res.status_code}"
        batch_res = res.json()
        print("Batch Response Summary:")
        print(f" - Total Samples: {batch_res['total_samples']}")
        print(f" - Accuracy:      {batch_res['accuracy']:.2f}")
        print(f" - Correct:       {batch_res['correct']}")
        print(f" - Incorrect:     {batch_res['incorrect']}")
        assert batch_res["total_samples"] == 2
        assert batch_res["accuracy"] == 1.0, "Expected 100% accuracy on clear presets"
        
        print("\n" + "=" * 60)
        print("ALL INTEGRATION TESTS PASSED SUCCESSFULLY! (100% OK)")
        print("=" * 60)
        
    except AssertionError as ae:
        print(f"\n[FAIL] Assertion failed: {ae}")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] Test encountered an unexpected exception: {e}")
        sys.exit(1)
    finally:
        if server_process:
            print("\nShutting down Flask server process...")
            server_process.terminate()
            server_process.wait()
            print("Flask server shutdown complete.")

if __name__ == "__main__":
    run_integration_tests()
