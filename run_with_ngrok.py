from pyngrok import ngrok
from app import app
import os

# --- STEP 1: PASTE YOUR TOKEN HERE ---
# Get it from: https://dashboard.ngrok.com/get-started/your-authtoken
AUTH_TOKEN = "3CcNYNu60DX8om913wTKjSmwqav_7uxNWyQ4yTMah6MErSHoM"

def start_server():
    try:
        # Set the auth token
        ngrok.set_auth_token(AUTH_TOKEN)
        
        # Cleanup: Close any existing ghost tunnels
        try:
            tunnels = ngrok.get_tunnels()
            for t in tunnels:
                ngrok.disconnect(t.public_url)
        except:
            pass
        
        # Start Ngrok Tunnel
        public_url = ngrok.connect(5000).public_url
        
        print("\n" + "="*50)
        print("🚀 PARKEASE IS LIVE ON THE INTERNET!")
        print(f"🔗 Public URL: {public_url}")
        print("="*50)
        print("\n👉 COPY the URL above and paste it into your Android App code.")
        print("👉 Keep this terminal OPEN while using the app.\n")

        # Run Flask App
        app.run(port=5000, debug=True, use_reloader=False)
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        print("\n💡 Tip: Make sure you pasted your correct Ngrok Auth Token in the script!")

if __name__ == "__main__":
    start_server()
