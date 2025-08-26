#!/usr/bin/env python3
import os
from dotenv import load_dotenv
import sys

# Load environment variables
load_dotenv()

if __name__ == '__main__':
    print("Starting Patient Portal application...")
    try:
        from app import app, init_db
        
        print("Successfully imported app modules")
        
        # Initialize database if needed
        init_db()
        print("Database initialized")
        
        # Run the application
        port = int(os.getenv('PORT', 5000))
        host = os.getenv('HOST', '127.0.0.1')
        debug = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
        
        print(f"Starting Patient Portal on http://{host}:{port}")
        print("Demo login: username='john_doe', password='password123'")
        
        app.run(debug=debug, host=host, port=port)
    except Exception as e:
        print(f"Error starting application: {str(e)}", file=sys.stderr)
        import traceback
        traceback.print_exc()
