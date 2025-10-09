import os
import requests
from google.cloud import dialogflow_v2 as dialogflow
from google.cloud import language_v1
from google.cloud import vision_v1
# from google.cloud import aiplatform  # For Vertex AI (stub)

GOOGLE_API_KEY = os.environ.get('AIzaSyA_4koSJ8GHc50rIX1hT4NN0R2xpWgsu0c')

# --- Dialogflow Chatbot ---
def send_to_dialogflow(session_id, text, language_code='en'):
    # Assumes service account JSON is set up in GOOGLE_APPLICATION_CREDENTIALS
    session_client = dialogflow.SessionsClient()
    session = session_client.session_path('361142621264', session_id)
    text_input = dialogflow.TextInput(text=text, language_code=language_code)
    query_input = dialogflow.QueryInput(text=text_input)
    response = session_client.detect_intent(request={"session": session, "query_input": query_input})
    return response.query_result.fulfillment_text

# --- Natural Language API for Auto-Categorization ---
def analyze_text_nlp(text):
    client = language_v1.LanguageServiceClient()
    document = language_v1.Document(content=text, type_=language_v1.Document.Type.PLAIN_TEXT)
    response = client.classify_text(request={'document': document})
    return response

# --- Vision API for Receipt OCR ---
def analyze_receipt_vision(image_path):
    client = vision_v1.ImageAnnotatorClient()
    with open(image_path, 'rb') as image_file:
        content = image_file.read()
    image = vision_v1.Image(content=content)
    response = client.text_detection(image=image)
    return response.text_annotations[0].description if response.text_annotations else ''

# --- Vertex AI Predictive Analytics (Stub) ---
def predict_with_vertex(data):
    # Placeholder for Vertex AI prediction
    return {'prediction': 'Not implemented'}

# --- Vertex AI Anomaly Detection (Stub) ---
def detect_anomaly_vertex(data):
    # Placeholder for Vertex AI anomaly detection
    return {'anomaly': False} 