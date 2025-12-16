import os
import base64
from flask import Flask, render_template, request
from werkzeug.utils import secure_filename
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage

# 1. Load Environment Variables
load_dotenv()

app = Flask(__name__)

# 2. Configuration
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# 3. Setup Gemini Model (Note: 1.5-Flash is Multimodal!)
llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", google_api_key=os.getenv("GOOGLE_API_KEY"))

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def image_to_base64(image_path):
    """Converts an image file to a Base64 string so Gemini can read it."""
    with open(image_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode('utf-8')

@app.route('/', methods=['GET', 'POST'])
def home():
    result = None
    filename = None
    error = None  # New variable to hold error messages
    
    if request.method == 'POST':
        # 1. Check for the file part
        if 'file' not in request.files:
            return render_template('index.html', error="System Error: The upload form is broken/missing.")
        
        file = request.files['file']
        
        # 2. Check if file is selected and allowed
        if file.filename == '':
            return render_template('index.html', error="Please select an image first.")
            
        if not allowed_file(file.filename):
            return render_template('index.html', error="Invalid File Type! Please upload PNG, JPG, or JPEG.")

        # If we get here, the file is good!
        if file:
            try:
                # Save file
                filename = secure_filename(file.filename)
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                
                # Get Question
                user_question = request.form.get("user_question", "")
                if not user_question:
                    final_prompt = "Analyze this image in detail. Tell me what you see."
                else:
                    final_prompt = user_question

                # Analyze
                image_b64 = image_to_base64(filepath)
                message = HumanMessage(
                    content=[
                        {"type": "text", "text": final_prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}}
                    ]
                )
                
                ai_response = llm.invoke([message])
                result = ai_response.content
                
            except Exception as e:
                # Catch any AI crashes
                return render_template('index.html', error=f"AI Error: {str(e)}")

    # Standard Return (Success or Initial Load)
    return render_template('index.html', uploaded_image=filename, result=result, error=error)

if __name__ == '__main__':
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    app.run(debug=True)