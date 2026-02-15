let chats = {};
let activeChat = null;
let isTyping = false;
let pinnedChats = new Set(); // Track pinned chats
let openMenuId = null; // Track which menu is open

/* ===== THEME ===== */
function toggleTheme() {
    const isDark = document.body.dataset.theme === "dark";
    document.body.dataset.theme = isDark ? "light" : "dark";
    document.getElementById("themeToggle").textContent = isDark ? "☀️" : "🌙";
    localStorage.setItem('theme', isDark ? "light" : "dark");
}

// Load saved theme
const savedTheme = localStorage.getItem('theme');
if (savedTheme) {
    document.body.dataset.theme = savedTheme;
    const themeToggle = document.getElementById("themeToggle");
    if (themeToggle) themeToggle.textContent = savedTheme === "dark" ? "🌙" : "☀️";
}

/* ===== SIDEBAR ===== */
function toggleSidebar() {
    const sidebar = document.querySelector(".sidebar");
    sidebar.classList.toggle("collapsed");
}

/* ===== CHAT LOGIC ===== */
function scrollBottom() {
    const messagesDiv = document.getElementById('messages');
    if (messagesDiv) messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

async function newChat() {
    try {
        const r = await fetch("/api/chat/new", { method: "POST" });
        const d = await r.json();
        const initialMsg = "Hi! I'm your RAG Assistant. 🚀\n\nUpload documents or ask a question to begin.";
        chats[d.chat_id] = {
            messages: [{ role: "assistant", content: initialMsg }],
            customTitle: null
        };
        activeChat = d.chat_id;
        saveToLocalStorage();
        renderSidebar();
        renderMessages();
    } catch (error) {
        showError("Failed to create new chat");
    }
}

async function loadChats() {
    const savedChats = localStorage.getItem('ragChats');
    const savedPinned = localStorage.getItem('ragPinnedChats');
    const savedActive = localStorage.getItem('ragActiveChat');

    if (savedChats) {
        try {
            chats = JSON.parse(savedChats);
            Object.keys(chats).forEach(chatId => {
                if (Array.isArray(chats[chatId])) {
                    chats[chatId] = { messages: chats[chatId], customTitle: null };
                }
            });
        } catch (e) {
            console.error('Failed to load chats:', e);
            chats = {};
        }
    }

    if (savedPinned) {
        try {
            pinnedChats = new Set(JSON.parse(savedPinned));
        } catch (e) {
            pinnedChats = new Set();
        }
    }

    if (savedActive && chats[savedActive]) {
        activeChat = savedActive;
    }

    if (Object.keys(chats).length === 0) {
        await newChat();
    } else {
        renderSidebar();
        renderMessages();
    }
}

function saveToLocalStorage() {
    localStorage.setItem('ragChats', JSON.stringify(chats));
    localStorage.setItem('ragPinnedChats', JSON.stringify(Array.from(pinnedChats)));
    if (activeChat) {
        localStorage.setItem('ragActiveChat', activeChat);
    }
}

function getChatTitle(chatId) {
    const chat = chats[chatId];
    if (chat && chat.customTitle) return chat.customTitle;
    const messages = chat ? chat.messages : [];
    if (!messages || messages.length === 0) return `Chat ${chatId.slice(0, 8)}...`;
    const firstUserMsg = messages.find(m => m.role === 'user');
    if (firstUserMsg) return firstUserMsg.content.slice(0, 30) + (firstUserMsg.content.length > 30 ? '...' : '');
    return `Chat ${chatId.slice(0, 8)}...`;
}

function renderSidebar() {
    const chatList = document.getElementById('chatList');
    if (!chatList) return;
    const sortedChats = Object.keys(chats).sort((a, b) => {
        const aPinned = pinnedChats.has(a);
        const bPinned = pinnedChats.has(b);
        if (aPinned && !bPinned) return -1;
        if (!aPinned && bPinned) return 1;
        return 0;
    });
    chatList.innerHTML = sortedChats.map(id => `
    <div class="chat-item ${id === activeChat ? 'active' : ''} ${pinnedChats.has(id) ? 'pinned' : ''}">
      <div class="chat-title" onclick="selectChat('${id}')">
        ${pinnedChats.has(id) ? '📌 ' : ''}${getChatTitle(id)}
      </div>
      <div class="chat-menu">
        <span onclick="toggleMenu(event,'${id}')">⋮</span>
        <div class="menu-dropdown" id="menu-${id}">
          <div onclick="renameChat('${id}')">✏️ Rename</div>
          <div onclick="togglePinChatMenu('${id}')">${pinnedChats.has(id) ? '📍 Unpin' : '📌 Pin'}</div>
          <div onclick="deleteChatMenu('${id}')">🗑️ Delete</div>
        </div>
      </div>
    </div>
  `).join("");
}

function selectChat(id) {
    activeChat = id;
    saveToLocalStorage();
    renderSidebar();
    renderMessages();
}

function deleteChat(chatId) {
    if (confirm('Delete this chat?')) {
        delete chats[chatId];
        pinnedChats.delete(chatId);
        if (activeChat === chatId) {
            const remainingChats = Object.keys(chats);
            activeChat = remainingChats.length > 0 ? remainingChats[0] : null;
            if (!activeChat) {
                newChat();
                return;
            }
        }
        saveToLocalStorage();
        renderSidebar();
        renderMessages();
    }
}

function toggleMenu(e, id) {
    e.stopPropagation();
    document.querySelectorAll(".menu-dropdown").forEach(m => m.style.display = "none");
    const menu = document.getElementById(`menu-${id}`);
    if (menu) menu.style.display = "block";
}

document.addEventListener("click", (e) => {
    if (!e.target.closest('.chat-menu')) {
        document.querySelectorAll(".menu-dropdown").forEach(m => m.style.display = "none");
    }
});

function togglePinChatMenu(id) {
    togglePinChat(id);
}

function deleteChatMenu(id) {
    deleteChat(id);
}

function renameChat(chatId) {
    const currentTitle = getChatTitle(chatId);
    const newTitle = prompt('Enter new chat name:', currentTitle);
    if (newTitle && newTitle.trim()) {
        chats[chatId].customTitle = newTitle.trim();
        saveToLocalStorage();
        renderSidebar();
    }
}

function togglePinChat(chatId) {
    if (pinnedChats.has(chatId)) {
        pinnedChats.delete(chatId);
    } else {
        pinnedChats.add(chatId);
    }
    saveToLocalStorage();
    renderSidebar();
}

function renderMessages() {
    const messagesDiv = document.getElementById('messages');
    if (!messagesDiv) return;
    const messagesList = chats[activeChat] ? chats[activeChat].messages : [];
    messagesDiv.innerHTML = messagesList.map((m, idx) => {
        const content = m.role === 'assistant' && typeof marked !== 'undefined'
            ? marked.parse(m.content)
            : escapeHtml(m.content);
        return `<div class="message-row ${m.role}"><div class="message ${m.role}">${m.role === 'assistant' ? `<button class="copy-btn" onclick="copyMessage(${idx})">📋 Copy</button>` : ''}<div class="message-content">${content}</div></div></div>`;
    }).join("");
    scrollBottom();
}

function escapeHtml(text) {
    if (typeof text !== 'string') return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function copyMessage(index) {
    const msg = chats[activeChat].messages[index];
    navigator.clipboard.writeText(msg.content).then(() => {
        const target = event.target;
        target.textContent = '✅ Copied!';
        setTimeout(() => { target.textContent = '📋 Copy'; }, 2000);
    });
}

function showTypingIndicator() {
    if (isTyping) return;
    isTyping = true;
    const messagesDiv = document.getElementById('messages');
    if (!messagesDiv) return;
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message-row assistant';
    typingDiv.id = 'typing-indicator';
    typingDiv.innerHTML = `
    <div class="message assistant">
      <div class="typing-indicator">
        <div class="typing-dot"></div><div class="typing-dot"></div><div class="typing-dot"></div>
      </div>
    </div>
  `;
    messagesDiv.appendChild(typingDiv);
    scrollBottom();
}

function hideTypingIndicator() {
    isTyping = false;
    const typingDiv = document.getElementById('typing-indicator');
    if (typingDiv) typingDiv.remove();
}

function showError(message) {
    const messagesDiv = document.getElementById('messages');
    if (!messagesDiv) return;
    const errorDiv = document.createElement('div');
    errorDiv.className = 'message-row assistant';
    errorDiv.innerHTML = `<div class="message assistant"><div class="error-message">❌ ${message}</div></div>`;
    messagesDiv.appendChild(errorDiv);
    scrollBottom();
}

/* ===== SEND MESSAGE (STREAMING) ===== */
async function sendMessage() {
    const inputEl = document.getElementById('input');
    const text = inputEl.value.trim();
    if (!text || !activeChat) return;

    inputEl.value = "";
    inputEl.style.height = 'auto';
    updateSendButton();

    chats[activeChat].messages.push({ role: "user", content: text });
    saveToLocalStorage();
    renderMessages();

    showTypingIndicator();

    try {
        const response = await fetch("/api/query", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ chat_id: activeChat, question: text })
        });

        if (!response.ok) throw new Error('Query failed');

        hideTypingIndicator();

        // Create holder for assistant message
        const msgObj = { role: "assistant", content: "" };
        chats[activeChat].messages.push(msgObj);
        const msgIndex = chats[activeChat].messages.length - 1;

        // Add message bubble to UI
        const messagesDiv = document.getElementById('messages');
        const row = document.createElement('div');
        row.className = `message-row assistant`;
        row.innerHTML = `<div class="message assistant" id="msg-${msgIndex}"><button class="copy-btn" onclick="copyMessage(${msgIndex})">📋 Copy</button><div class="message-content"></div></div>`;
        messagesDiv.appendChild(row);
        scrollBottom();

        const contentDiv = row.querySelector('.message-content');
        const reader = response.body.getReader();
        const decoder = new TextDecoder();

        while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            const chunk = decoder.decode(value, { stream: true });
            msgObj.content += chunk;

            // Tighten output: Trim and collapse redundant triple+ newlines
            const displayContent = msgObj.content.replace(/\n{3,}/g, '\n\n').trim();

            // Render markdown in real-time if possible, otherwise plain text
            if (typeof marked !== 'undefined') {
                contentDiv.innerHTML = marked.parse(displayContent);
            } else {
                contentDiv.textContent = displayContent;
            }
            scrollBottom();
        }

        saveToLocalStorage();
        renderSidebar();
    } catch (error) {
        hideTypingIndicator();
        showError("Failed to get response. Please try again.");
        console.error(error);
    }
}

/* ===== FILE UPLOAD ===== */
const fileInput = document.getElementById('fileInput');
if (fileInput) {
    fileInput.onchange = async () => {
        if (!activeChat) { showError("Please create a chat first"); return; }
        const file = fileInput.files[0];
        if (!file) return;
        const fd = new FormData();
        fd.append("file", file);
        chats[activeChat].messages.push({ role: "assistant", content: `<div class="file-indicator uploading">⏳ Uploading "${file.name}"...</div>` });
        renderMessages();
        try {
            const response = await fetch(`/api/upload?chat_id=${activeChat}`, { method: "POST", body: fd });
            if (!response.ok) throw new Error('Upload failed');
            chats[activeChat].messages[chats[activeChat].messages.length - 1] = { role: "assistant", content: `<div class="file-indicator success">✅ Document "${file.name}" uploaded successfully!</div>` };
            renderMessages();
            saveToLocalStorage();
        } catch (error) {
            chats[activeChat].messages[chats[activeChat].messages.length - 1] = { role: "assistant", content: `<div class="file-indicator error">❌ Failed to upload "${file.name}"</div>` };
            renderMessages();
            saveToLocalStorage();
        }
        fileInput.value = '';
    };
}

function updateSendButton() {
    const sBtn = document.getElementById('sendBtn');
    const i = document.getElementById('input');
    if (sBtn && i) sBtn.disabled = !i.value.trim();
}

const inputEl = document.getElementById('input');
if (inputEl) {
    inputEl.addEventListener('input', function () {
        this.style.height = 'auto';
        this.style.height = Math.min(this.scrollHeight, 200) + 'px';
        updateSendButton();
    });
    inputEl.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            const sBtn = document.getElementById('sendBtn');
            if (sBtn && !sBtn.disabled) sendMessage();
        }
    });
}

document.addEventListener('DOMContentLoaded', () => { loadChats(); });

window.toggleSidebar = toggleSidebar;
window.newChat = newChat;
window.selectChat = selectChat;
window.toggleMenu = toggleMenu;
window.renameChat = renameChat;
window.togglePinChatMenu = togglePinChatMenu;
window.deleteChatMenu = deleteChatMenu;
window.copyMessage = copyMessage;
window.toggleTheme = toggleTheme;
