import os
from flask import Flask, render_template, request, jsonify, session
from flask_session import Session
from openai import OpenAI
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'ai-chatbot-secret-2026')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///chats.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Database Model for persistent chat history
class ChatMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    role = db.Column(db.String(10), nullable=False) # 'user' or 'assistant'
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

with app.app_context():
    db.create_all()

app.config['SESSION_TYPE'] = 'filesystem'
Session(app)

# API Provider Configuration
GROQ_API_KEY = os.getenv('GROQ_API_KEY')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')

if GROQ_API_KEY:
    from groq import Groq
    client = Groq(api_key=GROQ_API_KEY)
    MODEL_NAME = "llama-3.3-70b-versatile" # Premium fast model
    PROVIDER = "groq"
elif OPENAI_API_KEY:
    client = OpenAI(api_key=OPENAI_API_KEY)
    MODEL_NAME = "gpt-4o"
    PROVIDER = "openai"
else:
    # FOREVER FREE MODE: Using Pollinations AI (No Key Required)
    client = None
    MODEL_NAME = "openai" # Pollinations uses 'openai' as model identifier for their best text model
    PROVIDER = "pollinations"
    print("STATUS: Using Pollinations AI (Forever Free Mode - No Key Required)")

@app.route('/')
def index():
    # Load all previous messages from DB to display on load
    history = ChatMessage.query.order_by(ChatMessage.timestamp.asc()).all()
    history_json = [{"role": m.role, "content": m.content} for m in history]
    return render_template('index.html', history=history_json)

@app.route('/chat', methods=['POST'])
def chat():
    user_message = request.json.get('message')
    if not user_message:
        return jsonify({'error': 'No message provided'}), 400

    history = session.get('history', [])
    
    # Keep history manageable (last 10 messages)
    if len(history) > 20: 
        history = history[-20:]

    history.append({"role": "user", "content": user_message})

    try:
        if PROVIDER == "pollinations":
            # Direct HTTP call to Pollinations AI (No key needed)
            import requests
            url = "https://text.pollinations.ai/"
            payload = {
                "messages": [{"role": "system", "content": "You are a professional AI assistant powered by Pollinations AI."}] + history,
                "model": MODEL_NAME,
                "jsonMode": False
            }
            response = requests.post(url, json=payload)
            bot_text = response.text
        elif PROVIDER == "groq":
            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=[{"role": "system", "content": "You are a professional AI assistant."}] + history
            )
            bot_text = response.choices[0].message.content
        else:
            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=[{"role": "system", "content": "You are a professional AI assistant."}] + history
            )
            bot_text = response.choices[0].message.content

        # Persistent storage in SQLite
        user_msg_db = ChatMessage(role="user", content=user_message)
        bot_msg_db = ChatMessage(role="assistant", content=bot_text)
        db.session.add(user_msg_db)
        db.session.add(bot_msg_db)
        db.session.commit()

        return jsonify({'reply': bot_text})

    except Exception as e:
        print(f"Error calling API: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/reset', methods=['POST'])
def reset():
    ChatMessage.query.delete()
    db.session.commit()
    return jsonify({'status': 'All history deleted permanently'})

if __name__ == '__main__':
    app.run(debug=True, port=5001) # Changed port to avoid any lingering local issues
