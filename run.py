"""PocketLLM Portal - Main entry point"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app

if __name__ == '__main__':
    app = create_app()
    print("=" * 60)
    print("PocketLLM Portal Backend")
    print("=" * 60)
    print("Starting server on http://0.0.0.0:5001")
    print("=" * 60)
    app.run(debug=False, host='0.0.0.0', port=8080)
