// The supplied server1.py exposes HTTP on port 3000. It has no recipient field,
// so messages are shared in one common list (not private one-to-one chats).
const API_BASE = (localStorage.getItem("CHAT_API_URL") || "http://localhost:3000").replace(/\/$/, "");
const username = localStorage.getItem("chat_username");
const messagesEl = document.getElementById("messages");
const messageForm = document.getElementById("messageForm");
const messageInput = document.getElementById("messageInput");
const contactList = document.getElementById("contactList");
const searchInput = document.getElementById("contactSearch");
const chatName = document.getElementById("chatName");
const chatStatus = document.getElementById("chatStatus");
const chatAvatar = document.getElementById("chatAvatar");
const chatError = document.getElementById("chatError");
let allMessages = [];
let selectedSender = "*";

if (!username) window.location.replace("index.html");
document.getElementById("accountName").textContent = username || "Your account";
document.getElementById("myAvatar").textContent = (username || "?").charAt(0).toUpperCase();

async function request(path, options = {}) {
    const response = await fetch(`${API_BASE}${path}`, options);
    const raw = await response.text();
    let data;
    try { data = raw ? JSON.parse(raw) : {}; }
    catch { throw new Error(raw || `Server returned ${response.status}`); }
    if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
    return data;
}

function formatTime(value) {
    if (!value) return "";
    return String(value);
}

function renderMessages() {
    messagesEl.innerHTML = '<p class="date-label">Messages</p>';
    const shown = selectedSender === "*" ? allMessages : allMessages.filter(m => m.sender === selectedSender);
    if (!shown.length) {
        const empty = document.createElement("p");
        empty.className = "date-label";
        empty.textContent = "No messages yet.";
        messagesEl.appendChild(empty);
        return;
    }
    shown.forEach(message => {
        const row = document.createElement("div");
        row.className = "message " + (message.sender === username ? "sent" : "received");
        const sender = document.createElement("strong");
        sender.textContent = message.sender;
        sender.style.display = "block";
        sender.style.marginBottom = "4px";
        const body = document.createElement("p");
        body.textContent = message.text || "";
        const time = document.createElement("span");
        time.textContent = formatTime(message.time);
        row.append(sender, body, time);
        messagesEl.appendChild(row);
    });
    messagesEl.scrollTop = messagesEl.scrollHeight;
}

function renderSenders() {
    const names = [...new Set(allMessages.map(m => m.sender).filter(Boolean))].filter(n => n !== "*");
    contactList.innerHTML = "";
    const entries = [{ name: "*", label: "All messages", avatar: "#" }, ...names.map(name => ({ name, label: name, avatar: name.charAt(0).toUpperCase() }))];
    entries.forEach(entry => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "contact" + (selectedSender === entry.name ? " active" : "");
        button.dataset.contact = entry.name;
        const avatar = document.createElement("span");
        avatar.className = "avatar";
        avatar.textContent = entry.avatar;
        const text = document.createElement("span");
        text.className = "contact-text";
        const title = document.createElement("strong");
        title.textContent = entry.label;
        const subtitle = document.createElement("small");
        subtitle.textContent = entry.name === "*" ? "Shared message list" : "Message sender";
        text.append(title, subtitle);
        button.append(avatar, text);
        button.addEventListener("click", () => {
            selectedSender = entry.name;
            chatName.textContent = entry.label;
            chatAvatar.textContent = entry.avatar;
            chatStatus.textContent = entry.name === "*" ? "Messages stored on server" : "Messages from this sender";
            renderSenders();
            applySearch();
            renderMessages();
        });
        contactList.appendChild(button);
    });
}

function applySearch() {
    const term = searchInput.value.trim().toLowerCase();
    [...contactList.querySelectorAll(".contact")].forEach(button => {
        const label = button.querySelector("strong").textContent.toLowerCase();
        button.style.display = label.includes(term) ? "flex" : "none";
    });
}

async function loadMessages() {
    try {
        const data = await request("/api/messages");
        allMessages = Array.isArray(data) ? data : [];
        // The original API may return a message object when the database is empty.
        renderSenders();
        applySearch();
        renderMessages();
        chatError.textContent = "";
    } catch (error) {
        chatError.textContent = `Could not load messages: ${error.message}`;
    }
}

messageForm.addEventListener("submit", async event => {
    event.preventDefault();
    const text = messageInput.value.trim();
    if (!text) return;
    try {
        const time = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
        await request("/api/send", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ sender: username, text, time })
        });
        messageInput.value = "";
        // Return to the shared view so the newly sent message is visible.
        selectedSender = "*";
        chatName.textContent = "All messages";
        chatAvatar.textContent = "#";
        await loadMessages();
        messageInput.focus();
    } catch (error) { chatError.textContent = `Could not send message: ${error.message}`; }
});

searchInput.addEventListener("input", applySearch);
document.getElementById("logoutLink").addEventListener("click", () => localStorage.removeItem("chat_username"));

if (username) {
    loadMessages();
    // Refresh the shared message list periodically to show messages from others.
    setInterval(loadMessages, 3000);
}
