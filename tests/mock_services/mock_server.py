"""
Mock n8n server for testing webhook functionality
"""

import logging

from flask import Flask, jsonify, request

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Store received webhooks for testing
received_webhooks = []


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint."""
    return jsonify({"status": "healthy"}), 200


@app.route("/webhook/<path:webhook_path>", methods=["POST"])
def webhook(webhook_path):
    """Mock webhook endpoint that accepts all webhooks."""
    data = request.get_json()

    logger.info(f"Received webhook: {webhook_path}")
    logger.info(f"Payload: {data}")

    # Store for testing
    received_webhooks.append(
        {"path": webhook_path, "data": data, "headers": dict(request.headers)}
    )

    # Simulate successful response
    return (
        jsonify(
            {
                "success": True,
                "message": "Webhook received",
                "path": webhook_path,
                "received_data": data,
            }
        ),
        200,
    )


@app.route("/webhook-async/<path:webhook_path>", methods=["POST"])
def webhook_async(webhook_path):
    """Mock async webhook that returns a job ID."""
    data = request.get_json()

    logger.info(f"Received async webhook: {webhook_path}")

    # Return job ID for async processing
    return (
        jsonify(
            {"success": True, "job_id": "test-job-12345", "message": "Job started"}
        ),
        200,
    )


@app.route("/webhook-error/<path:webhook_path>", methods=["POST"])
def webhook_error(webhook_path):
    """Mock webhook that returns an error."""
    return jsonify({"error": "Simulated error", "message": "This is a test error"}), 500


@app.route("/test/received", methods=["GET"])
def get_received():
    """Get all received webhooks (for testing)."""
    return jsonify(received_webhooks), 200


@app.route("/test/clear", methods=["POST"])
def clear_received():
    """Clear received webhooks (for testing)."""
    received_webhooks.clear()
    return jsonify({"message": "Cleared"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5678, debug=True)
