import os
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

from backend.service import PipelineService

def create_app():
    # Flask app setup with static folder pointing to frontend/
    # We will serve frontend files from the 'frontend' directory in workspace root
    workspace_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    frontend_dir = os.path.join(workspace_dir, "frontend")
    results_dir = os.path.join(workspace_dir, "results")
    
    app = Flask(__name__, static_folder=frontend_dir, static_url_path="")
    CORS(app)
    
    service = PipelineService()
    
    # Static UI Routes
    @app.route("/")
    def serve_index():
        return send_from_directory(frontend_dir, "index.html")
        
    @app.route("/<path:path>")
    def serve_static(path):
        return send_from_directory(frontend_dir, path)
        
    # Serve results assets (plots, images)
    @app.route("/results/<path:filename>")
    def serve_results(filename):
        return send_from_directory(results_dir, filename)
        
    # API Routes
    @app.route("/api/health", methods=["GET"])
    def health():
        status_info = service.get_status()
        return jsonify({
            "status": "healthy",
            "model_ready": status_info["status"] == "completed",
            "model_state": status_info["status"]
        })
        
    @app.route("/api/train", methods=["POST"])
    def train_model():
        started, message = service.start_training()
        if not started:
            return jsonify({"error": message}), 400
        return jsonify({"message": message})
        
    @app.route("/api/train/status", methods=["GET"])
    def train_status():
        return jsonify(service.get_status())
        
    @app.route("/api/metrics", methods=["GET"])
    def get_metrics():
        metrics_data = service.get_metrics()
        if "error" in metrics_data:
            return jsonify(metrics_data), 400
        return jsonify(metrics_data)
        
    @app.route("/api/predict", methods=["POST"])
    def predict():
        data = request.get_json()
        if not data or "features" not in data:
            return jsonify({"error": "Invalid request. 'features' object is required."}), 400
            
        result = service.predict(data["features"])
        if "error" in result:
            return jsonify(result), 400
        return jsonify(result)
        
    @app.route("/api/predict/batch", methods=["POST"])
    def predict_batch():
        data = request.get_json()
        if not data or "samples" not in data:
            return jsonify({"error": "Invalid request. 'samples' list is required."}), 400
            
        result = service.predict_batch(data["samples"])
        if "error" in result:
            return jsonify(result), 400
        return jsonify(result)
        
    return app

if __name__ == "__main__":
    app = create_app()
    # Runs on port defined by environment variable (Render standard) or default 5050
    port = int(os.environ.get("PORT", 5050))
    app.run(host="0.0.0.0", port=port, debug=False)
