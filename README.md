# ViralGen AI 🚀

AI-powered Multi-Modal Advertisement Generator built with Flask, Ollama, and Pollinations AI.

## 📌 Features

* ✨ AI-generated marketing ad copy
* 🖼️ AI image prompt generation
* 🎨 Automatic poster creation
* 📜 Ad history storage using SQLite
* 🌙 Modern dark/light UI
* 🔄 Regenerate headlines, captions, CTA, hashtags
* 📥 Download generated posters
* 🤖 Local LLM support using Ollama

---

## 🛠️ Technologies Used

* Python
* Flask
* SQLite
* Ollama
* Pollinations AI
* Bootstrap 5
* Pillow (PIL)

---

## 📂 Project Structure

```bash id="gmdwzz"
ViralGenAI/
│
├── app.py
├── requirements.txt
├── database.db
│
├── templates/
│   └── index.html
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── generated/
│
└── README.md
```

---

## ⚙️ Installation

### 1️⃣ Clone Repository

```bash id="1izzzr"
git clone https://github.com/YOUR_USERNAME/viralgen-ai.git
cd viralgen-ai
```

---

### 2️⃣ Install Dependencies

```bash id="jlwm0p"
pip install -r requirements.txt
```

---

### 3️⃣ Install Ollama

Download Ollama:

[Ollama Official Website](https://ollama.com?utm_source=chatgpt.com)

Install model:

```bash id="3wnx5r"
ollama pull llama3.2
```

Start Ollama:

```bash id="pwc4dq"
ollama serve
```

---

## ▶️ Run Project

```bash id="6ovl56"
python app.py
```

Open browser:

```bash id="9jl7i0"
http://127.0.0.1:5000
```

---

## 🧠 How It Works

1. User enters product details
2. Flask backend sends prompt to Ollama
3. AI generates:

   * Headline
   * Caption
   * CTA
   * Hashtags
4. AI image prompt generated
5. Pollinations API creates image
6. Pillow creates final poster
7. Results saved in SQLite database

---


Example:

```md id="qvj3wu"
![Home Page](screenshots/home.png)
![Generated Poster](screenshots/poster.png)
```

---

## 📦 API Endpoints

| Endpoint                | Method | Description        |
| ----------------------- | ------ | ------------------ |
| `/`                     | GET    | Home Page          |
| `/generate`             | POST   | Generate Ad        |
| `/history`              | GET    | View History       |
| `/download/<type>/<id>` | GET    | Download Poster    |
| `/regenerate`           | POST   | Regenerate Content |

---

## 🔥 Future Improvements

* Multi-language support
* Video ad generation
* Social media scheduling
* User authentication
* Cloud deployment
* Advanced AI templates

---

## 👨‍💻 Author

**Hemant Lohar**

---
