from flask import Flask, render_template, request, jsonify, send_file, url_for
from flask_cors import CORS
import requests
import json
import os
import sqlite3
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
import io
import base64
from pathlib import Path
import subprocess
import platform
import sys

app = Flask(__name__)
CORS(app)

# Configuration
OLLAMA_API_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3.2"  # Updated to latest version
IMAGE_API_URL = "https://image.pollinations.ai/prompt/"
DB_NAME = "database.db"
GENERATED_FOLDER = "static/generated"

# Ensure generated folder exists
os.makedirs(GENERATED_FOLDER, exist_ok=True)

# Database initialization
def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS history
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  product_name TEXT,
                  product_description TEXT,
                  target_audience TEXT,
                  platform TEXT,
                  tone TEXT,
                  headline TEXT,
                  caption TEXT,
                  cta TEXT,
                  hashtags TEXT,
                  image_prompt TEXT,
                  image_path TEXT,
                  poster_path TEXT,
                  created_at TIMESTAMP)''')
    conn.commit()
    conn.close()

init_db()

# Function to check if Ollama is running
def check_ollama_status():
    """Check if Ollama service is running"""
    try:
        # Try to connect to Ollama API
        response = requests.get("http://localhost:11434/api/tags", timeout=3)
        if response.status_code == 200:
            models = response.json().get('models', [])
            return True, models
        return False, []
    except:
        return False, []

# Function to start Ollama if not running
def ensure_ollama_running():
    """Check if Ollama is running and attempt to start if not"""
    is_running, models = check_ollama_status()
    
    if is_running:
        return True, "Ollama is running"
    
    # Try to start Ollama
    try:
        system = platform.system()
        if system == "Windows":
            subprocess.Popen(["ollama", "serve"], 
                           creationflags=subprocess.CREATE_NO_WINDOW)
        elif system == "Darwin":  # Mac
            subprocess.Popen(["ollama", "serve"])
        else:  # Linux
            subprocess.Popen(["ollama", "serve"])
        
        # Wait a moment and check again
        import time
        time.sleep(3)
        
        is_running, models = check_ollama_status()
        if is_running:
            return True, "Ollama started successfully"
        else:
            return False, "Could not start Ollama. Please start it manually with 'ollama serve'"
    except Exception as e:
        return False, f"Error starting Ollama: {str(e)}"

# Function to get available models or install if none
def ensure_model_available():
    """Check if we have models and suggest installation if not"""
    is_running, models = check_ollama_status()
    
    if not is_running:
        return False, "Ollama is not running"
    
    if not models:
        return False, "No models found. Please install a model: ollama pull llama3.2"
    
    # Check if our preferred model is available
    model_names = [m.get('name', '') for m in models]
    if OLLAMA_MODEL not in model_names:
        available = ', '.join(model_names)
        return True, f"Model '{OLLAMA_MODEL}' not found. Available: {available}"
    
    return True, f"Model {OLLAMA_MODEL} available"

# Ollama API call function
def call_ollama(prompt, temperature=0.7):
    # First ensure Ollama is running
    status, message = ensure_ollama_running()
    if not status:
        return f"Error: {message}"
    
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": temperature,
            "top_p": 0.9,
            "num_predict": 500
        }
    }
    
    try:
        # Increased timeout for model loading
        response = requests.post(OLLAMA_API_URL, json=payload, timeout=60)
        if response.status_code == 200:
            return response.json()["response"]
        else:
            error_msg = f"Ollama API Error ({response.status_code}): {response.text}"
            return f"Error: {error_msg}"
    except requests.exceptions.ConnectionError:
        return "Error: Cannot connect to Ollama. Please ensure it's running on http://localhost:11434"
    except requests.exceptions.Timeout:
        return "Error: Ollama request timed out. The model might be loading. Please try again."
    except Exception as e:
        return f"Error: {str(e)}"

# Generate ad copy using Ollama
def generate_ad_copy(product_name, product_description, target_audience, platform, tone):
    prompt = f"""Generate high converting marketing ad copy for the following product:

Product Name: {product_name}
Product Description: {product_description}
Target Audience: {target_audience}
Platform: {platform}
Tone: {tone}

Please format the response EXACTLY as follows (do not add any other text):

HEADLINE: [generate catchy headline]
CAPTION: [generate engaging caption 2-3 sentences]
CTA: [generate call to action]
HASHTAGS: [generate 5-7 relevant hashtags]

Make it creative and focused on the {tone} tone for {platform} platform."""

    response = call_ollama(prompt, temperature=0.8)
    
    # Check if response is an error
    if response.startswith("Error:"):
        return {
            'headline': response,
            'caption': 'Please check Ollama installation',
            'cta': 'Review setup instructions',
            'hashtags': '#ollama #setup #help'
        }
    
    # Parse the response
    try:
        lines = response.strip().split('\n')
        result = {
            'headline': '',
            'caption': '',
            'cta': '',
            'hashtags': ''
        }
        
        for line in lines:
            if line.startswith('HEADLINE:'):
                result['headline'] = line.replace('HEADLINE:', '').strip()
            elif line.startswith('CAPTION:'):
                result['caption'] = line.replace('CAPTION:', '').strip()
            elif line.startswith('CTA:'):
                result['cta'] = line.replace('CTA:', '').strip()
            elif line.startswith('HASHTAGS:'):
                result['hashtags'] = line.replace('HASHTAGS:', '').strip()
        
        return result
    except Exception as e:
        return {
            'headline': 'Error parsing response',
            'caption': str(e),
            'cta': 'Try again',
            'hashtags': '#error'
        }

# Generate image prompt using Ollama
def generate_image_prompt(product_name, product_description, tone, headline):
    prompt = f"""Create a detailed image generation prompt for an AI image generator like Stable Diffusion or DALL-E. The image will be used for a marketing ad poster.

Product: {product_name}
Description: {product_description}
Tone: {tone}
Headline: {headline}

Generate a descriptive image prompt that is 50-100 words long, focused on creating a stunning marketing visual. Include details about:
- Lighting
- Background
- Colors
- Style
- Composition
- Camera angle (if applicable)

Return ONLY the image prompt, nothing else."""

    response = call_ollama(prompt, temperature=0.9)
    
    if response.startswith("Error:"):
        return response
    
    return response.strip()

# Generate image from prompt using Pollinations API
def generate_image(image_prompt, filename):
    # Clean and encode the prompt for URL
    encoded_prompt = requests.utils.quote(image_prompt)
    image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=800&height=1200&nologo=true"
    
    try:
        response = requests.get(image_url, timeout=30)
        if response.status_code == 200:
            image_path = os.path.join(GENERATED_FOLDER, filename)
            with open(image_path, 'wb') as f:
                f.write(response.content)
            return image_path
    except Exception as e:
        print(f"Error generating image: {e}")
    return None

# Create poster with Pillow
def create_poster(headline, cta, image_path, filename):
    try:
        # Open the generated image
        img = Image.open(image_path)
        
        # Create a poster layout
        poster_width = 800
        poster_height = 1200
        
        # Create new image with dark overlay
        poster = Image.new('RGB', (poster_width, poster_height), '#1a1a2e')
        
        # Resize image to fit top portion
        img = img.resize((760, 700), Image.LANCZOS)
        poster.paste(img, (20, 20))
        
        # Add overlay for text
        overlay = Image.new('RGBA', (poster_width, 400), (26, 26, 46, 200))
        poster.paste(overlay, (0, 740), overlay)
        
        draw = ImageDraw.Draw(poster)
        
        # Try to load fonts, fall back to default
        try:
            # Try multiple common font locations
            font_paths = [
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",  # Linux
                "/System/Library/Fonts/Helvetica.ttc",  # Mac
                "C:\\Windows\\Fonts\\arial.ttf",  # Windows
                "arial.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
            ]
            
            headline_font = None
            for font_path in font_paths:
                if os.path.exists(font_path):
                    headline_font = ImageFont.truetype(font_path, 48)
                    break
            
            if headline_font is None:
                headline_font = ImageFont.load_default()
                
            cta_font = ImageFont.truetype(font_path, 36) if headline_font else ImageFont.load_default()
        except:
            headline_font = ImageFont.load_default()
            cta_font = ImageFont.load_default()
        
        # Add headline
        draw.text((40, 780), headline, font=headline_font, fill='#6c63ff')
        
        # Add CTA button
        button_x, button_y = 250, 900
        button_width, button_height = 300, 60
        draw.rounded_rectangle(
            [button_x, button_y, button_x + button_width, button_y + button_height],
            radius=10,
            fill='#6c63ff'
        )
        
        # Center CTA text in button
        cta_bbox = draw.textbbox((0, 0), cta, font=cta_font)
        cta_width = cta_bbox[2] - cta_bbox[0]
        draw.text(
            (button_x + (button_width - cta_width) / 2, button_y + 10),
            cta,
            font=cta_font,
            fill='white'
        )
        
        # Save poster
        poster_path = os.path.join(GENERATED_FOLDER, filename)
        poster.save(poster_path, 'PNG')
        return poster_path
        
    except Exception as e:
        print(f"Error creating poster: {e}")
        # If poster creation fails, return the original image
        return image_path

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/check-ollama', methods=['GET'])
def check_ollama():
    """Endpoint to check Ollama status"""
    is_running, models = check_ollama_status()
    model_names = [m.get('name', '') for m in models]
    
    return jsonify({
        'ollama_running': is_running,
        'models': model_names,
        'model_available': OLLAMA_MODEL in model_names
    })

@app.route('/generate', methods=['POST'])
def generate():
    data = request.json
    
    product_name = data.get('product_name')
    product_description = data.get('product_description')
    target_audience = data.get('target_audience')
    platform = data.get('platform')
    tone = data.get('tone')
    
    # Check Ollama status
    is_running, models = check_ollama_status()
    
    if not is_running:
        return jsonify({
            'error': 'Ollama is not running. Please start Ollama with: ollama serve',
            'headline': 'Ollama Not Running',
            'caption': 'Please start Ollama service first',
            'cta': 'Run: ollama serve',
            'hashtags': '#setup #ollama',
            'image_prompt': 'Ollama service not available',
            'success': False
        }), 503
    
    if not models:
        return jsonify({
            'error': 'No models installed. Please run: ollama pull llama3.2',
            'headline': 'No Models Found',
            'caption': 'Please install a model using: ollama pull llama3.2',
            'cta': 'Install Model',
            'hashtags': '#install #model',
            'image_prompt': 'No AI models available',
            'success': False
        }), 503
    
    # Generate ad copy
    ad_copy = generate_ad_copy(product_name, product_description, target_audience, platform, tone)
    
    # Check for errors in ad copy
    if ad_copy['headline'].startswith('Error:'):
        return jsonify({
            'error': ad_copy['headline'],
            'headline': ad_copy['headline'],
            'caption': ad_copy['caption'],
            'cta': ad_copy['cta'],
            'hashtags': ad_copy['hashtags'],
            'image_prompt': 'Generation failed',
            'success': False
        }), 500
    
    # Generate image prompt
    image_prompt = generate_image_prompt(product_name, product_description, tone, ad_copy['headline'])
    
    # Generate unique filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    image_filename = f"image_{timestamp}.png"
    poster_filename = f"poster_{timestamp}.png"
    
    # Generate image
    image_path = generate_image(image_prompt, image_filename)
    
    # Create poster
    poster_path = None
    if image_path:
        poster_path = create_poster(ad_copy['headline'], ad_copy['cta'], image_path, poster_filename)
    
    # Save to database
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''INSERT INTO history 
                 (product_name, product_description, target_audience, platform, tone, 
                  headline, caption, cta, hashtags, image_prompt, image_path, poster_path, created_at)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
              (product_name, product_description, target_audience, platform, tone,
               ad_copy['headline'], ad_copy['caption'], ad_copy['cta'], ad_copy['hashtags'],
               image_prompt, image_path, poster_path, datetime.now()))
    conn.commit()
    history_id = c.lastrowid
    conn.close()
    
    response_data = {
        'id': history_id,
        'headline': ad_copy['headline'],
        'caption': ad_copy['caption'],
        'cta': ad_copy['cta'],
        'hashtags': ad_copy['hashtags'],
        'image_prompt': image_prompt,
        'image_path': url_for('static', filename=f'generated/{image_filename}') if image_path else None,
        'poster_path': url_for('static', filename=f'generated/{poster_filename}') if poster_path else None,
        'success': True
    }
    
    return jsonify(response_data)

@app.route('/history')
def get_history():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT * FROM history ORDER BY created_at DESC LIMIT 50')
    history = [dict(row) for row in c.fetchall()]
    conn.close()
    return jsonify(history)

@app.route('/download/<type>/<int:id>')
def download(type, id):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute('SELECT * FROM history WHERE id = ?', (id,))
    item = c.fetchone()
    conn.close()
    
    if not item:
        return "Not found", 404
    
    if type == 'poster':
        path = item['poster_path']
    elif type == 'image':
        path = item['image_path']
    else:
        return "Invalid type", 400
    
    if path and os.path.exists(path):
        return send_file(path, as_attachment=True)
    return "File not found", 404

@app.route('/regenerate', methods=['POST'])
def regenerate():
    data = request.json
    field = data.get('field')
    product_name = data.get('product_name')
    product_description = data.get('product_description')
    target_audience = data.get('target_audience')
    platform = data.get('platform')
    tone = data.get('tone')
    
    if field == 'image_prompt':
        new_prompt = generate_image_prompt(product_name, product_description, tone, "")
        return jsonify({'image_prompt': new_prompt})
    else:
        prompt = f"""Regenerate ONLY the {field} for this product:
Product: {product_name}
Description: {product_description}
Target Audience: {target_audience}
Platform: {platform}
Tone: {tone}

Return ONLY the {field} text, nothing else."""
        
        result = call_ollama(prompt, temperature=0.9)
        return jsonify({field: result.strip()})

if __name__ == '__main__':
    # Check Ollama status on startup
    print("Checking Ollama status...")
    is_running, models = check_ollama_status()
    
    if is_running:
        print(f"✅ Ollama is running")
        print(f"Available models: {[m.get('name', '') for m in models]}")
    else:
        print("❌ Ollama is not running")
        print("Please start Ollama with: ollama serve")
        print("Then install a model: ollama pull llama3.2")
    
    app.run(debug=True, port=5000)