// Set this to the forwarded URL of port 3000 when the frontend and backend
// are opened from different Codespaces ports/domains. Example: https://<codespace>-3000.app.github.dev
const API_BASE = (localStorage.getItem("CHAT_API_URL") || "http://localhost:3000").replace(/\/$/, "");

const authWrapper = document.getElementById("authWrapper");
const loginForm = document.getElementById("loginForm");
const registerForm = document.getElementById("registerForm");

document.getElementById("goRegister").addEventListener("click", () => authWrapper.classList.add("active"));
document.getElementById("goLogin").addEventListener("click", () => authWrapper.classList.remove("active"));

async function apiRequest(path, data) {
    const response = await fetch(`${API_BASE}${path}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data)
    });
    const raw = await response.text();
    let result;
    try { result = raw ? JSON.parse(raw) : {}; }
    catch { result = { error: raw || `Server returned ${response.status}` }; }
    if (!response.ok) throw new Error(result.error || `Request failed (${response.status})`);
    return result;
}

function showMessage(id, text, isError = true) {
    const el = document.getElementById(id);
    el.textContent = text;
    el.style.color = isError ? "#c62828" : "#16803c";
}

loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const username = loginForm.elements.username.value.trim();
    const password = loginForm.elements.password.value;
    if (!username || !password) return showMessage("loginMessage", "Please enter username and password.");
    const button = loginForm.querySelector("button[type=submit]");
    button.disabled = true;
    showMessage("loginMessage", "Connecting...", false);
    try {
        await apiRequest("/api/login", { user_name: username, password });
        // The original backend responds only with WELCOME, so keep the username locally.
        localStorage.setItem("chat_username", username);
        window.location.href = "chat.html";
    } catch (error) {
        showMessage("loginMessage", error.message);
    } finally { button.disabled = false; }
});

registerForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const username = registerForm.elements.username.value.trim();
    const email = registerForm.elements.email.value.trim();
    const password = registerForm.elements.password.value;
    if (!username || !email || !password) return showMessage("registerMessage", "Please fill in all fields.");
    if (!registerForm.elements.email.checkValidity()) return showMessage("registerMessage", "Please enter a valid email address.");
    if (password.length < 6) return showMessage("registerMessage", "Password must contain at least 6 characters.");
    const button = registerForm.querySelector("button[type=submit]");
    button.disabled = true;
    showMessage("registerMessage", "Creating account...", false);
    try {
        await apiRequest("/api/register", { user_name: username, email, password });
        // Registration does not create a login session in the supplied backend.
        showMessage("registerMessage", "Account created. You can now log in.", false);
        registerForm.reset();
        authWrapper.classList.remove("active");
        loginForm.elements.username.value = username;
    } catch (error) {
        showMessage("registerMessage", error.message);
    } finally { button.disabled = false; }
});
