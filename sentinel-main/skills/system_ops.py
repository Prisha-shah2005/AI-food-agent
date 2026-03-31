import datetime
import os
import requests

# =========================
# ⏱️ TIME TOOL
# =========================
def get_current_time() -> str:
    now = datetime.datetime.now()
    return now.strftime("%Y-%m-%d %H:%M:%S")

# =========================
# 📁 FILE SYSTEM (SECURE)
# =========================
WORKSPACE_DIR = os.path.abspath(os.getenv('WORKSPACE_DIR', r'Z:\dbotk'))

def _resolve_path(filepath: str) -> str:
    if not os.path.isabs(filepath):
        return os.path.abspath(os.path.join(WORKSPACE_DIR, filepath))
    return os.path.abspath(filepath)

def _is_safe_path(path: str) -> bool:
    return path.startswith(WORKSPACE_DIR)

def read_local_file(filepath: str) -> str:
    requested_path = _resolve_path(filepath)

    if not _is_safe_path(requested_path):
        return "❌ Access denied: outside workspace."

    try:
        with open(requested_path, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return f"❌ File not found: {requested_path}"
    except Exception as e:
        return f"❌ Error: {str(e)}"

def write_local_file(filepath: str, content: str) -> str:
    requested_path = _resolve_path(filepath)

    if not _is_safe_path(requested_path):
        return "❌ Write blocked: outside workspace."

    try:
        os.makedirs(os.path.dirname(requested_path), exist_ok=True)
        with open(requested_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"✅ File written: {requested_path}"
    except Exception as e:
        return f"❌ Error: {str(e)}"

# =========================
# 🍔 FOOD ORDER TOOL (NEW)
# =========================
MUNCHMATE_URL = "http://127.0.0.1:8000"
MUNCHMATE_API_KEY = "munchmate-secret-123"

def place_food_order(items, payment_method, address):
    try:
        response = requests.post(
            f"{MUNCHMATE_URL}/order",
            json={
                "items": items,
                "payment_method": payment_method,
                "address": address
            },
            headers={
                "x-api-key": MUNCHMATE_API_KEY
            },
            timeout=5
        )

        return response.json()

    except Exception as e:
        return {"error": str(e)}

# =========================
# 🧠 TOOL SCHEMAS (UPDATED)
# =========================
TOOL_SCHEMAS = [

    # 🌐 Web Search
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the web for real-time information.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"}
                },
                "required": ["query"]
            }
        }
    },

    # ⏱️ Time
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "Get current system time.",
            "parameters": {"type": "object", "properties": {}}
        }
    },

    # 📁 Read File
    {
        "type": "function",
        "function": {
            "name": "read_local_file",
            "description": "Read a local file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string"}
                },
                "required": ["filepath"]
            }
        }
    },

    # ✍️ Write File (dangerous)
    {
        "type": "function",
        "function": {
            "name": "write_local_file",
            "description": "Write to a file (requires approval).",
            "parameters": {
                "type": "object",
                "properties": {
                    "filepath": {"type": "string"},
                    "content": {"type": "string"}
                },
                "required": ["filepath", "content"]
            }
        }
    },

    # 🍔 FOOD ORDER (🔥 NEW MAIN FEATURE)
    {
        "type": "function",
        "function": {
            "name": "place_food_order",
            "description": "Order food from MunchMate backend. Use when user asks to order food.",
            "parameters": {
                "type": "object",
                "properties": {
                    "items": {
                        "type": "array",
                        "items": {"type": "string"}
                    },
                    "payment_method": {
                        "type": "string",
                        "description": "cod, upi, card, online"
                    },
                    "address": {
                        "type": "string"
                    }
                },
                "required": ["items", "payment_method", "address"]
            }
        }
    }
]