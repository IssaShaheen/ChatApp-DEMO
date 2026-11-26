from socket import *
import threading

serverPort = 3001
# Create UDP socket (AF_INET = IPv4, SOCK_DGRAM = UDP)
serverSocket = socket(AF_INET, SOCK_DGRAM)
# Bind socket to local port number
serverSocket.bind(("", serverPort))
print("The server is running on port 3001")


def task_client(message, clientAddress):
    try:
        modifiedMessage = message.decode().strip()
        parts = modifiedMessage.split()

        if not parts:
            response = "Error: Empty message"
        else:
            if len(parts) >= 2 and parts[0].lower() == "typing":
                response = f"{parts[1]} is typing..."
            elif len(parts) >= 2 and parts[0].lower() == "online":
                response = f"{parts[1]} is online"
            else:
                response = f"Received: {modifiedMessage}"
    except Exception:
        response = "Error: Invalid operation"

    # Send response back to the client
    serverSocket.sendto(response.encode(), clientAddress)


while True:
    # Receive message and client address
    message, clientAddress = serverSocket.recvfrom(2048)

    # Start a separate thread for each incoming packet
    clientThread = threading.Thread(target=task_client,args=(message, clientAddress))
    clientThread.start()
