import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from llama_cpp import Llama
from huggingface_hub import hf_hub_download

MODEL_REPO = os.getenv("MODEL_REPO", "Qwen/Qwen2.5-0.5B-Instruct-GGUF")
MODEL_FILE = os.getenv("MODEL_FILE", "qwen2.5-0.5b-instruct-q4_k_m.gguf")
N_CTX = int(os.getenv("N_CTX", "2048"))
N_THREADS = int(os.getenv("N_THREADS", "2"))

app = FastAPI(title="COCONUT AI Cloud API")
model = None

class ChatRequest(BaseModel):
    message: str

@app.on_event("startup")
def load_model():
    global model
    path = hf_hub_download(repo_id=MODEL_REPO, filename=MODEL_FILE)
    model = Llama(
        model_path=path,
        n_ctx=N_CTX,
        n_threads=N_THREADS,
        n_batch=128,
        verbose=False
    )

@app.get("/")
def home():
    return {"name": "COCONUT AI", "status": "online"}

@app.get("/health")
def health():
    return {"ready": model is not None}

@app.post("/chat")
def chat(body: ChatRequest):
    if model is None:
        raise HTTPException(status_code=503, detail="Model is still loading. Try again shortly.")
    message = body.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    if len(message) > 6000:
        raise HTTPException(status_code=413, detail="Message is too long (maximum 6000 characters).")
    result = model.create_chat_completion(
        messages=[
            {"role": "system", "content": "You are COCONUT AI, a helpful, friendly and clear assistant."},
            {"role": "user", "content": message}
        ],
        max_tokens=500,
        temperature=0.7
    )
    return {"response": result["choices"][0]["message"]["content"]}
