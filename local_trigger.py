"""
Local Trigger Server for Saudi LinkedIn Bot.

This module provides a webhook server that can be run on a local machine
(in Riyadh) to receive triggers from GitHub Actions and execute the 
LinkedIn bot locally, avoiding the "Impossible Travel" detection.

Architecture:
    GitHub Actions (Trigger Only)
            │
            ▼
    Webhook/Repository Dispatch
            │
            ▼
    Local Machine (Real Execution in Riyadh)

Usage:
    # Run locally
    python local_trigger.py
    
    # Expose to internet (using ngrok)
    ngrok http 5000
    
    # Configure GitHub secrets:
    # - TRIGGER_TOKEN: Secure token for authorization
    # - WEBHOOK_URL: Your ngrok URL

Environment Variables:
    TRIGGER_TOKEN: Authorization token (required)
    PORT: Server port (default: 5000)
    LOG_LEVEL: Logging level (default: INFO)
"""

import os
import sys
import json
import logging
import subprocess
import hashlib
import hmac
from pathlib import Path
from typing import Dict, Optional, Any
from datetime import datetime

# Try to import Flask/FastAPI, but make it optional
try:
    from flask import Flask, request, jsonify
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False

try:
    from fastapi import FastAPI, Request, HTTPException, Header
    from fastapi.responses import JSONResponse
    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# =============================================================================
# CONFIGURATION
# =============================================================================

TRIGGER_TOKEN = os.getenv("TRIGGER_TOKEN", "")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")
PORT = int(os.getenv("PORT", "5000"))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Bot directory
BOT_DIR = Path(__file__).parent
MAIN_SCRIPT = BOT_DIR / "main.py"

# Log file for trigger history
LOG_DIR = BOT_DIR / "data" / "triggers"
LOG_DIR.mkdir(parents=True, exist_ok=True)


# =============================================================================
# LOGGING FUNCTIONS
# =============================================================================

def log_trigger(
    event_type: str,
    status: str,
    details: str = "",
    duration_seconds: float = 0.0,
    error: Optional[str] = None
):
    """
    Log trigger execution to file.
    
    Args:
        event_type: Type of trigger event
        status: Status (success, failed, skipped)
        details: Additional details
        duration_seconds: How long the trigger took
        error: Error message if failed
    """
    log_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "event_type": event_type,
        "status": status,
        "details": details,
        "duration_seconds": duration_seconds,
        "error": error,
    }
    
    try:
        log_file = LOG_DIR / "trigger_history.json"
        
        # Load existing logs
        logs = []
        if log_file.exists():
            with open(log_file, 'r') as f:
                logs = json.load(f)
        
        logs.append(log_entry)
        
        # Keep only last 1000 entries
        logs = logs[-1000:]
        
        with open(log_file, 'w') as f:
            json.dump(logs, f, indent=2)
    except Exception as e:
        logger.warning(f"Failed to log trigger: {e}")


def verify_signature(payload: str, signature: str) -> bool:
    """
    Verify webhook signature using HMAC.
    
    Args:
        payload: Raw request payload
        signature: Signature from header
        
    Returns:
        True if signature is valid
    """
    if not WEBHOOK_SECRET:
        return True  # Skip verification if no secret
    
    if not signature:
        return False
    
    expected_signature = hmac.new(
        WEBHOOK_SECRET.encode(),
        payload.encode(),
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(f"sha256={expected_signature}", signature)


# =============================================================================
# BOT EXECUTION
# =============================================================================

def execute_bot(event_type: str = "manual", payload: Optional[Dict] = None) -> Dict[str, Any]:
    """
    Execute the LinkedIn bot locally.
    
    Args:
        event_type: Type of event that triggered execution
        payload: Optional payload from webhook
        
    Returns:
        Result dictionary with status and output
    """
    start_time = datetime.utcnow()
    
    logger.info(f"Executing LinkedIn bot (event: {event_type})")
    
    # Check if main script exists
    if not MAIN_SCRIPT.exists():
        error_msg = f"Main script not found: {MAIN_SCRIPT}"
        logger.error(error_msg)
        return {
            "status": "error",
            "error": error_msg,
            "timestamp": start_time.isoformat(),
        }
    
    # Build command
    cmd = [sys.executable, str(MAIN_SCRIPT)]
    
    # Add any arguments from payload
    if payload:
        # Pass relevant payload data as environment variables
        for key, value in payload.items():
            if isinstance(value, str):
                os.environ[f"TRIGGER_{key.upper()}"] = value
    
    try:
        # Execute bot
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=3600,  # 1 hour timeout
            cwd=str(BOT_DIR),
        )
        
        duration = (datetime.utcnow() - start_time).total_seconds()
        
        if result.returncode == 0:
            logger.info(f"Bot executed successfully in {duration:.1f}s")
            log_trigger(event_type, "success", f"Duration: {duration:.1f}s", duration)
            
            return {
                "status": "success",
                "output": result.stdout[-5000:] if result.stdout else "",  # Last 5000 chars
                "duration_seconds": duration,
                "timestamp": start_time.isoformat(),
            }
        else:
            error_msg = result.stderr[-2000:] if result.stderr else "Unknown error"
            logger.error(f"Bot execution failed: {error_msg}")
            log_trigger(event_type, "failed", error_msg, duration, error_msg)
            
            return {
                "status": "failed",
                "error": error_msg,
                "output": result.stdout[-2000:] if result.stdout else "",
                "duration_seconds": duration,
                "timestamp": start_time.isoformat(),
            }
            
    except subprocess.TimeoutExpired:
        duration = (datetime.utcnow() - start_time).total_seconds()
        error_msg = "Bot execution timed out after 1 hour"
        logger.error(error_msg)
        log_trigger(event_type, "failed", error_msg, duration, error_msg)
        
        return {
            "status": "failed",
            "error": error_msg,
            "duration_seconds": duration,
            "timestamp": start_time.isoformat(),
        }
        
    except Exception as e:
        duration = (datetime.utcnow() - start_time).total_seconds()
        error_msg = str(e)
        logger.exception(f"Bot execution error: {error_msg}")
        log_trigger(event_type, "failed", error_msg, duration, error_msg)
        
        return {
            "status": "failed",
            "error": error_msg,
            "duration_seconds": duration,
            "timestamp": start_time.isoformat(),
        }


def check_prerequisites() -> bool:
    """
    Check if prerequisites are met for local trigger.
    
    Returns:
        True if all prerequisites are met
    """
    # Check if trigger token is set
    if not TRIGGER_TOKEN:
        logger.warning("TRIGGER_TOKEN not set - webhook will not be secure!")
    
    # Check if main script exists
    if not MAIN_SCRIPT.exists():
        logger.error(f"Main script not found: {MAIN_SCRIPT}")
        return False
    
    return True


# =============================================================================
# FLASK APP
# =============================================================================

def create_flask_app() -> Optional[Flask]:
    """Create Flask application for webhook server."""
    if not FLASK_AVAILABLE:
        return None
    
    app = Flask(__name__)
    
    @app.route('/health', methods=['GET'])
    def health():
        """Health check endpoint."""
        return jsonify({
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
        })
    
    @app.route('/webhook', methods=['POST'])
    def webhook():
        """Main webhook endpoint for GitHub Actions."""
        # Verify authorization
        auth_header = request.headers.get('Authorization', '')
        if TRIGGER_TOKEN and auth_header != f"Bearer {TRIGGER_TOKEN}":
            logger.warning("Unauthorized webhook request")
            return jsonify({"error": "Unauthorized"}), 401
        
        # Verify signature if secret is set
        if WEBHOOK_SECRET:
            signature = request.headers.get('X-Hub-Signature-256', '')
            if not verify_signature(request.get_data(as_text=True), signature):
                logger.warning("Invalid webhook signature")
                return jsonify({"error": "Invalid signature"}), 401
        
        # Get event type
        event_type = request.headers.get('X-GitHub-Event', 'manual')
        
        # Get payload
        payload = request.get_json() or {}
        
        logger.info(f"Received webhook (event: {event_type})")
        
        # Execute bot
        result = execute_bot(event_type, payload)
        
        status_code = 200 if result["status"] == "success" else 500
        return jsonify(result), status_code
    
    @app.route('/trigger', methods=['POST'])
    def manual_trigger():
        """Manual trigger endpoint for testing."""
        # Verify authorization
        auth_header = request.headers.get('Authorization', '')
        if TRIGGER_TOKEN and auth_header != f"Bearer {TRIGGER_TOKEN}":
            return jsonify({"error": "Unauthorized"}), 401
        
        # Get payload
        payload = request.get_json() or {}
        event_type = payload.get('event_type', 'manual')
        
        logger.info(f"Manual trigger (event: {event_type})")
        
        # Execute bot
        result = execute_bot(event_type, payload)
        
        status_code = 200 if result["status"] == "success" else 500
        return jsonify(result), status_code
    
    @app.route('/status', methods=['GET'])
    def status():
        """Get recent trigger status."""
        log_file = LOG_DIR / "trigger_history.json"
        
        if not log_file.exists():
            return jsonify({"triggers": []})
        
        try:
            with open(log_file, 'r') as f:
                logs = json.load(f)
            
            return jsonify({
                "triggers": logs[-10:],  # Last 10 triggers
                "count": len(logs),
            })
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    return app


# =============================================================================
# FASTAPI APP
# =============================================================================

def create_fastapi_app() -> Optional[FastAPI]:
    """Create FastAPI application for webhook server."""
    if not FASTAPI_AVAILABLE:
        return None
    
    app = FastAPI(title="LinkedIn Bot Local Trigger")
    
    @app.get("/health")
    async def health():
        """Health check endpoint."""
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
        }
    
    @app.post("/webhook")
    async def webhook(
        request: Request,
        authorization: Optional[str] = Header(None),
        x_hub_signature_256: Optional[str] = Header(None),
        x_github_event: Optional[str] = Header(None),
    ):
        """Main webhook endpoint for GitHub Actions."""
        # Verify authorization
        if TRIGGER_TOKEN and authorization != f"Bearer {TRIGGER_TOKEN}":
            raise HTTPException(status_code=401, detail="Unauthorized")
        
        # Verify signature if secret is set
        if WEBHOOK_SECRET and x_hub_signature_256:
            payload = await request.body()
            payload_str = payload.decode()
            if not verify_signature(payload_str, x_hub_signature_256):
                raise HTTPException(status_code=401, detail="Invalid signature")
        
        # Get event type
        event_type = x_github_event or "manual"
        
        # Get payload
        payload = await request.json()
        
        logger.info(f"Received webhook (event: {event_type})")
        
        # Execute bot
        result = execute_bot(event_type, payload)
        
        status_code = 200 if result["status"] == "success" else 500
        return JSONResponse(content=result, status_code=status_code)
    
    @app.post("/trigger")
    async def manual_trigger(
        request: Request,
        authorization: Optional[str] = Header(None),
    ):
        """Manual trigger endpoint for testing."""
        # Verify authorization
        if TRIGGER_TOKEN and authorization != f"Bearer {TRIGGER_TOKEN}":
            raise HTTPException(status_code=401, detail="Unauthorized")
        
        # Get payload
        payload = await request.json()
        event_type = payload.get('event_type', 'manual')
        
        logger.info(f"Manual trigger (event: {event_type})")
        
        # Execute bot
        result = execute_bot(event_type, payload)
        
        status_code = 200 if result["status"] == "success" else 500
        return JSONResponse(content=result, status_code=status_code)
    
    @app.get("/status")
    async def status():
        """Get recent trigger status."""
        log_file = LOG_DIR / "trigger_history.json"
        
        if not log_file.exists():
            return {"triggers": []}
        
        try:
            with open(log_file, 'r') as f:
                logs = json.load(f)
            
            return {
                "triggers": logs[-10:],
                "count": len(logs),
            }
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
    
    return app


# =============================================================================
# MAIN
# =============================================================================

def main():
    """Main entry point for local trigger server."""
    logger.info("Starting Local Trigger Server")
    logger.info(f"Bot directory: {BOT_DIR}")
    logger.info(f"Main script: {MAIN_SCRIPT}")
    
    # Check prerequisites
    if not check_prerequisites():
        logger.error("Prerequisites check failed!")
        sys.exit(1)
    
    # Try to create app
    app = None
    
    # Try FastAPI first (preferred)
    if FASTAPI_AVAILABLE:
        try:
            app = create_fastapi_app()
            if app:
                import uvicorn
                logger.info("Using FastAPI server")
                uvicorn.run(app, host="0.0.0.0", port=PORT)
                return
        except Exception as e:
            logger.warning(f"FastAPI failed: {e}")
    
    # Fall back to Flask
    if FLASK_AVAILABLE:
        try:
            app = create_flask_app()
            if app:
                logger.info("Using Flask server")
                app.run(host="0.0.0.0", port=PORT, debug=False)
                return
        except Exception as e:
            logger.warning(f"Flask failed: {e}")
    
    # No web framework available
    logger.error("""
No web framework available. Please install one of:
    
    # For FastAPI (recommended)
    pip install fastapi uvicorn
    
    # For Flask
    pip install flask

Then run this script again.
""")
    sys.exit(1)


if __name__ == "__main__":
    main()
