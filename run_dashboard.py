import http.server
import socketserver
import webbrowser
import os
import sys

PORT = 8000
DIRECTORY = "dashboard"

class DashboardHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        # Serve files from the dashboard directory
        super().__init__(*args, directory=DIRECTORY, **kwargs)

def main():
    # Verify the dashboard folder exists
    if not os.path.exists(DIRECTORY):
        print(f"Error: Directory '{DIRECTORY}' does not exist.", file=sys.stderr)
        sys.exit(1)

    # Use socketserver to enable port re-use
    socketserver.TCPServer.allow_reuse_address = True
    
    try:
        with socketserver.TCPServer(("", PORT), DashboardHTTPRequestHandler) as httpd:
            url = f"http://localhost:{PORT}"
            print("======================================================================")
            print("SYMBIONET AI - BUSINESS TELEMETRY DASHBOARD SERVER")
            print("======================================================================")
            print(f"Server successfully started at: {url}")
            print("Press Ctrl+C to terminate the server session.")
            print("----------------------------------------------------------------------")
            
            # Automatically launch the web browser
            webbrowser.open(url)
            
            # Start serving requests
            httpd.serve_forever()
            
    except KeyboardInterrupt:
        print("\n[Server Shutdown] Keyboard interrupt received. Exiting...")
    except Exception as e:
        print(f"Error starting dashboard server: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
