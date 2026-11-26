from socket import *
import json
import threading
import hashlib

serverPort = 3000
serverSocket = socket(AF_INET, SOCK_STREAM)
serverSocket.bind(("", serverPort))
serverSocket.listen(10)
print("The server is running on port 3000")

USERS_FILE = "users.json"
MESSAGES_FILE = "messages.json"

messages_lock = threading.Lock()

def load_users():
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return []

user_DB = load_users()


def load_messages():
    try:
        with open(MESSAGES_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return []
message_DB =load_messages()

def save_users(user_DB):
    with open(USERS_FILE, "w", encoding="utf-8") as file:
        json.dump(user_DB, file, indent=4, ensure_ascii=False)


def save_messages(message_DB):
    with open(MESSAGES_FILE, "w", encoding="utf-8") as file:
        json.dump(message_DB, file, indent=4, ensure_ascii=False)


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def register(body_text):
    try:
        data = json.loads(body_text)
    except json.JSONDecodeError:
        return "400 Bad Request", json.dumps({"error": "Invalid JSON"})

    user_name = data.get("user_name")
    email = data.get("email")
    password = data.get("password")
    if not user_name or not email or not password:
        return "400 Bad Request", json.dumps({"error": "please fill out this field"})
    if  "@" not in email:
        return "400 Bad Request", json.dumps({"error": "please include an '@' in the email address"})
    for u in user_DB:
        if u.get("user_name") == user_name:
            return "400 Bad Request", json.dumps(
                {"error": "user_name is already taken"},
                ensure_ascii=False,
            )
        if u.get("email") == email:
            return "400 Bad Request", json.dumps(
                {"error": "email is already registered"},
                ensure_ascii=False,
            )
    if not user_DB:
        new_id = 0
    else:
        id_list = [u.get("id") for u in user_DB if u.get("id") is not None]
        if id_list :   
            new_id=max(id_list)+1
        else:
            new_id = 0    

    id = new_id              
    user = {
        "id": id,
        "user_name": user_name,
        "email": email,
        "password": hash_password(password),
    }
    user_DB.append(user)
    save_users(user_DB)
    return "201 Created", json.dumps(
        {"id": id, "user_name": user_name, "email": email},
        ensure_ascii=False,
    )


def login(body_text):
    try:
        data = json.loads(body_text)
    except json.JSONDecodeError:
        return "400 Bad Request", json.dumps({"error": "Invalid JSON"})

    user_name = data.get("user_name")
    password = data.get("password")
    if not user_name or not password:
        return "400 Bad Request", json.dumps(
            {"error": "user_name and password are required"}
        )

    hashed = hash_password(password)
    for u in user_DB:
        if u.get("user_name") == user_name and u.get("password") == hashed:
            return "200 OK", json.dumps({"message": "WELCOME"}, ensure_ascii=False)

    return "401 Unauthorized", json.dumps(
        {"error": "You aren't registered "}, ensure_ascii=False
    )


def delete_users(body_text):
    try:
        data = json.loads(body_text)
        id = data.get("id")
        item = [u for u in user_DB if u.get("id") == int(id)]
        if len(item) == 0:
            return "404 Not Found", json.dumps({"error": "User not found"})
        else:
            user_DB.remove(item[0])
            save_users(user_DB)
            return "200 OK", json.dumps(
                {"message": "this account is deleted"}, ensure_ascii=False
            )
    except json.JSONDecodeError:
        return "400 Bad Request", json.dumps({"error": "Invalid JSON"})


def get_messages():
    try:
        with messages_lock:
            if not message_DB:
                return "200 OK", json.dumps({"message": "You're Conversation list is Empty"}, ensure_ascii=False,)
            return "200 OK", json.dumps(message_DB, ensure_ascii=False)
    except json.JSONDecodeError:
        return "400 Bad Request", json.dumps({"error": "Invalid JSON"})


def user_messages(username):
    name = (username or "").strip()
    if not name:
        return "400 Bad Request", json.dumps(
            {"error": "username is required"}, ensure_ascii=False)

    with messages_lock:
        msgs = [m for m in message_DB if m.get("sender", "").strip() == name]

    if not msgs:
        return "200 OK", json.dumps(
            {"message": "No messages found"}, ensure_ascii=False)

    return "200 OK", json.dumps(msgs, ensure_ascii=False)


def send_messages(body_text):
    try:
        data = json.loads(body_text)
        sender = (data.get("sender") or "").strip()
        text = (data.get("text") or "").strip()
        time = (data.get("time") or "").strip()

        if not sender or not text or not time:
         return "400 Bad Request", json.dumps({"error": "Missing sender, text, or time"})

        message = {
        "sender": sender,
        "text": text,
        "time": time,
          }

        with messages_lock:
         message_DB.append(message)
         save_messages(message_DB)

        return "201 Created", json.dumps({"sender": sender, "text": text, "time": time},ensure_ascii=False,)
    except json.JSONDecodeError:
            return "400 Bad Request", json.dumps({"error": "Invalid JSON"})

def send_response(client_socket, status, body, content_type="application/json"):
    body = body.encode("utf-8")

    headers = (
        f"HTTP/1.1 {status}\r\n"
        f"Content-Type: {content_type}; charset=utf-8\r\n"
        f"Content-Length: {len(body)}\r\n"
        "Access-Control-Allow-Origin: *\r\n"
        "Access-Control-Allow-Methods: GET, POST, DELETE, OPTIONS\r\n"
        "Access-Control-Allow-Headers: Content-Type\r\n"
        "Connection: close\r\n"
        "\r\n"
    ).encode("utf-8")
    response = headers + body
    client_socket.send(response)


def task(clientSocket, addr):
    try:
        request = clientSocket.recv(2048).decode("utf-8")
        if request:
            request_line = request.splitlines()[0]
            method, path, version = request_line.split()
            parts = request.split("\r\n\r\n", 1)
            body_text = parts[1] if len(parts) > 1 else ""
            if method == "OPTIONS":
                send_response(clientSocket, "204 No Content", "", "text/plain")
                return            

            # GET
            if method == "GET":
                if path == "/":
                 send_response(clientSocket,"200 OK","<h1>Welcome to  our Application</h1>","text/html",)

                elif  path == "/api/messages" :
                  status, response_body = get_messages()
                  send_response(clientSocket,status,response_body)

                elif  path.startswith("/api/messages/"):
                  username = path.split("/")[3].strip()
                  status, response_body = user_messages(username)
                  send_response(clientSocket, status, response_body)
            # POST

            elif method == "POST":
                if path == "/api/register":
                    status, response_body = register(body_text)
                    send_response(clientSocket, status, response_body)
                elif path == "/api/login":
                    status, response_body = login(body_text)
                    send_response(clientSocket, status, response_body)

                elif path == "/api/send":
                    status,response_body = send_messages(body_text)
                    send_response(clientSocket,status,response_body)
            # DELETE
            elif method == "DELETE" :
                if path == "/api/delete" :
                 status, response_body = delete_users(body_text)
                 send_response(clientSocket, status, response_body)

            # Others

            else:
                send_response(
                    clientSocket, "404 Not Found", "<h1>404 Not Found</h1>", "text/html"
                )            
    except Exception as e:
        print("ACTUAL ERROR:", repr(e))
        send_response(
            clientSocket, "400 Bad Request", "<h1>ERROR 400</h1>", "text/html"
        )

    clientSocket.close()


while True:
    
        clientSocket, addr = serverSocket.accept()
        clientThread = threading.Thread(target=task, args=(clientSocket, addr))
        clientThread.start()
