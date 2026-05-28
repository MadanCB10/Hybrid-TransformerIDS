import sys
import argparse

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Hybrid CNN+Transformer+XGBoost IDS Entrypoint")
    parser.add_argument("mode", choices=["server", "train", "test"], default="server", nargs="?",
                        help="Mode to run: 'server' (start web server), 'train' (run ML pipeline), 'test' (run integration tests)")
    args = parser.parse_args()
    
    if args.mode == "server":
        print("Starting Flask Backend Server...")
        from backend.app import create_app
        app = create_app()
        app.run(host="0.0.0.0", port=5050, debug=False)
        
    elif args.mode == "train":
        print("Starting ML Pipeline Training...")
        from run import run_pipeline
        run_pipeline({"epochs": 15, "num_features": 30})
        
    elif args.mode == "test":
        print("Running E2E Integration Tests...")
        from tests_ids.test_api import run_integration_tests
        run_integration_tests()
