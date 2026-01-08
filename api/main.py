

# from fastapi import FastAPI, HTTPException
# from fastapi.middleware.cors import CORSMiddleware
# from fastapi.staticfiles import StaticFiles
# from fastapi.responses import FileResponse
# from pydantic import BaseModel
# import random
# import string
# from datetime import datetime, timedelta
# import os

# app = FastAPI()

# # Enable CORS
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # Create static directory if it doesn't exist
# if not os.path.exists("static"):
#     os.makedirs("static")

# # Mount static files
# app.mount("/static", StaticFiles(directory="static"), name="static")

# # In-memory storage (use Redis or database for production)
# text_storage = {}

# class TextData(BaseModel):
#     text: str
#     expiry_hours: int = 24

# class TextResponse(BaseModel):
#     code: str
#     expiry: str

# def generate_code(length=6):
#     """Generate a random alphanumeric code"""
#     return ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))

# def cleanup_expired():
#     """Remove expired entries"""
#     current_time = datetime.now()
#     expired_codes = [code for code, data in text_storage.items() 
#                      if data['expiry'] < current_time]
#     for code in expired_codes:
#         del text_storage[code]

# @app.get("/")
# async def read_root():
#     """Serve the main HTML page"""
#     return FileResponse('static/index.html')

# @app.post("/api/share", response_model=TextResponse)
# async def share_text(data: TextData):
#     """Create a new text share and return a code"""
#     cleanup_expired()
    
#     # Generate unique code
#     code = generate_code()
#     while code in text_storage:
#         code = generate_code()
    
#     # Store text with expiry
#     expiry = datetime.now() + timedelta(hours=data.expiry_hours)
#     text_storage[code] = {
#         'text': data.text,
#         'expiry': expiry,
#         'created': datetime.now()
#     }
#     print(code ,"lllllllllllllllllllllllll")
#     return TextResponse(
#         code=code,
#         expiry=expiry.strftime("%Y-%m-%d %H:%M:%S")
#     )

# @app.get("/api/retrieve/{code}")
# async def retrieve_text(code: str):
#     """Retrieve text using the code"""
#     cleanup_expired()
    
#     code = code.upper()
#     print(code,"ccccccccccccccccccc")
    
#     if code not in text_storage:
#         raise HTTPException(status_code=404, detail="Code not found or expired")
    
#     data = text_storage[code]
#     print(data)
#     print(data['text'],"888888888888888888888888888888")
    
#     return {
#         "text": data['text'],
#         "expiry": data['expiry'].strftime("%Y-%m-%d %H:%M:%S")
#     }

# @app.delete("/api/delete/{code}")
# async def delete_text(code: str):
#     """Delete a text share"""
#     code = code.upper()
    
#     if code not in text_storage:
#         raise HTTPException(status_code=404, detail="Code not found")
    
#     del text_storage[code]
#     return {"message": "Text deleted successfully"}

# @app.get("/api/stats")
# async def get_stats():
#     """Get current storage stats"""
#     cleanup_expired()
#     return {
#         "active_shares": len(text_storage),
#         "server_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#     }


from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import random
import string
from datetime import datetime, timedelta
import os
import asyncio
from typing import Dict, Any

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create static directory if it doesn't exist
if not os.path.exists("static"):
    os.makedirs("static")

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# In-memory storage with asyncio lock for thread safety
text_storage: Dict[str, Dict[str, Any]] = {}
storage_lock = asyncio.Lock()

class TextData(BaseModel):
    text: str
    expiry_hours: int = 24

class TextResponse(BaseModel):
    code: str
    expiry: str

async def generate_code(length: int = 6) -> str:
    """Generate a random alphanumeric code asynchronously"""
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))

async def cleanup_expired() -> int:
    """Remove expired entries asynchronously"""
    async with storage_lock:
        current_time = datetime.now()
        expired_codes = [
            code for code, data in text_storage.items() 
            if data['expiry'] < current_time
        ]
        for code in expired_codes:
            del text_storage[code]
        return len(expired_codes)

async def store_text(code: str, text: str, expiry: datetime) -> None:
    """Store text with thread-safe lock"""
    async with storage_lock:
        text_storage[code] = {
            'text': text,
            'expiry': expiry,
            'created': datetime.now()
        }

async def get_text(code: str) -> Dict[str, Any]:
    """Retrieve text with thread-safe lock"""
    async with storage_lock:
        if code not in text_storage:
            raise HTTPException(status_code=404, detail="Code not found or expired")
        return text_storage[code].copy()

async def delete_text_entry(code: str) -> None:
    """Delete text entry with thread-safe lock"""
    async with storage_lock:
        if code not in text_storage:
            raise HTTPException(status_code=404, detail="Code not found")
        del text_storage[code]

async def get_storage_stats() -> Dict[str, Any]:
    """Get storage statistics with thread-safe lock"""
    async with storage_lock:
        return {
            'active_shares': len(text_storage),
            'entries': list(text_storage.keys())
        }

@app.on_event("startup")
async def startup_event():
    """Run cleanup task periodically on startup"""
    asyncio.create_task(periodic_cleanup())
    print("🚀 TextShare server started successfully!")
    print("📁 Serving files from 'static' folder")
    print("🔄 Periodic cleanup task initiated")

async def periodic_cleanup():
    """Background task to clean up expired entries every hour"""
    while True:
        try:
            await asyncio.sleep(3600)  # Run every hour
            cleaned = await cleanup_expired()
            if cleaned > 0:
                print(f"🧹 Cleaned up {cleaned} expired entries")
        except Exception as e:
            print(f"❌ Cleanup error: {e}")

@app.get("/")
async def read_root():
    """Serve the main HTML page"""
    return FileResponse('static/index.html')

@app.post("/api/share", response_model=TextResponse)
async def share_text(data: TextData):
    """Create a new text share and return a code"""
    # Cleanup expired entries first
    await cleanup_expired()
    
    # Generate unique code
    code = await generate_code()
    async with storage_lock:
        while code in text_storage:
            code = await generate_code()
    
    # Store text with expiry
    expiry = datetime.now() + timedelta(hours=data.expiry_hours)
    await store_text(code, data.text, expiry)
    
    print(f"✅ Generated code: {code} | Expires: {expiry.strftime('%Y-%m-%d %H:%M:%S')}")
    
    return TextResponse(
        code=code,
        expiry=expiry.strftime("%Y-%m-%d %H:%M:%S")
    )

@app.get("/api/retrieve/{code}")
async def retrieve_text(code: str):
    """Retrieve text using the code"""
    # Cleanup expired entries first
    await cleanup_expired()
    
    code = code.upper()
    print(f"🔍 Retrieving code: {code}")
    
    # Get text data
    data = await get_text(code)
    
    print(f"✅ Retrieved text for code: {code} | Length: {len(data['text'])} chars")
    
    return {
        "text": data['text'],
        "expiry": data['expiry'].strftime("%Y-%m-%d %H:%M:%S")
    }

@app.delete("/api/delete/{code}")
async def delete_text(code: str):
    """Delete a text share"""
    code = code.upper()
    
    await delete_text_entry(code)
    
    print(f"🗑️ Deleted code: {code}")
    
    return {"message": "Text deleted successfully"}

@app.get("/api/stats")
async def get_stats():
    """Get current storage stats"""
    await cleanup_expired()
    
    stats = await get_storage_stats()
    
    return {
        "active_shares": stats['active_shares'],
        "server_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }

