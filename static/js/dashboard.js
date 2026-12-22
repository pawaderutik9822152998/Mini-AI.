
let allChats = [];

const messagesArea = document.getElementById("messagesArea");
const messageInput = document.getElementById("messageInput");
const chatForm = document.getElementById("chatForm");
const sendBtn = document.getElementById("sendBtn");
const chatList = document.getElementById("chatList");
const newChatBtn = document.getElementById("newChatBtn");
const chatSearchInput = document.getElementById("chatSearchInput");

let currentChatId = null;


// LOAD CHATS
async function loadChats() {
    try {
        const response = await fetch("/api/chats");
        const data = await response.json();

        if (!response.ok) {
            console.error(data.error);
            return;
        }

        allChats = data.chats;
        renderChats(allChats);

    } catch (error) {
        console.error("Chat list error:", error);
    }
}


// DISPLAY CHATS
function renderChats(chats) {
    chatList.innerHTML = "";

    chats.forEach(chat => {
        const wrapper = document.createElement("div");
        wrapper.className = "chat-item-wrapper";

        const item = document.createElement("button");
        item.className = "chat-item";
        item.textContent = chat.title;
        item.type = "button";

        if (Number(chat.id) === Number(currentChatId)) {
            item.classList.add("active");
        }

        item.addEventListener("click", () => loadHistory(chat.id));

        const deleteButton = document.createElement("button");
        deleteButton.className = "delete-chat-btn";
        deleteButton.textContent = "×";
        deleteButton.type = "button";

        deleteButton.addEventListener("click", () => {
            deleteChat(chat.id);
        });

        wrapper.appendChild(item);
        wrapper.appendChild(deleteButton);
        chatList.appendChild(wrapper);
    });
}


// SEARCH CHATS
if (chatSearchInput) {
    chatSearchInput.addEventListener("input", function () {
        const searchText = this.value.toLowerCase().trim();

        const filteredChats = allChats.filter(chat =>
            chat.title.toLowerCase().includes(searchText)
        );

        renderChats(filteredChats);
    });
}


// WELCOME SCREEN
function showWelcome() {
    messagesArea.innerHTML = `
        <div class="welcome-screen">
            <div class="welcome-icon">✦</div>
            <h1>What can I help you with?</h1>
            <p>Ask anything. Learn something. Create something.</p>

            <div class="suggestion-grid">
                <button class="suggestion">Explain Python in simple words</button>
                <button class="suggestion">Give me a project idea</button>
                <button class="suggestion">Help me prepare for interview</button>
                <button class="suggestion">Write a professional email</button>
            </div>
        </div>
    `;

    document.querySelectorAll(".suggestion").forEach(button => {
        button.addEventListener("click", () => {
            messageInput.value = button.textContent;
            sendMessage();
        });
    });
}


// ADD MESSAGE


function addMessage(role, content) {
    const row = document.createElement("div");

    row.className = "message-row " +
        (role === "user" ? "user-message" : "ai-message");

    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = role === "user" ? "U" : "✦";

    const messageContent = document.createElement("div");
    messageContent.className = "message-content";

    const name = document.createElement("strong");
    name.textContent = role === "user" ? "You" : "MiniAI";

    const text = document.createElement("div");
    text.className = "message-text";

    if (role === "assistant" && typeof marked !== "undefined") {
        text.innerHTML = marked.parse(content);

        // Copy Code buttons
        text.querySelectorAll("pre").forEach((pre) => {
            const code = pre.querySelector("code");
            if (!code) return;

            const copyButton = document.createElement("button");
            copyButton.className = "copy-code-btn";
            copyButton.textContent = "Copy Code";
            copyButton.type = "button";

            copyButton.addEventListener("click", async () => {
                try {
                    await navigator.clipboard.writeText(code.innerText);
                    copyButton.textContent = "Copied!";
                } catch (error) {
                    copyButton.textContent = "Copy failed";
                }

                setTimeout(() => {
                    copyButton.textContent = "Copy Code";
                }, 2000);
            });

            pre.appendChild(copyButton);
        });

        // Copy Complete Response button
        const copyResponse = document.createElement("button");
        copyResponse.className = "copy-response-btn";
        copyResponse.textContent = "Copy Response";
        copyResponse.type = "button";

        copyResponse.addEventListener("click", async () => {
            try {
                await navigator.clipboard.writeText(content);
                copyResponse.textContent = "Copied!";
            } catch (error) {
                copyResponse.textContent = "Copy failed";
            }

            setTimeout(() => {
                copyResponse.textContent = "Copy Response";
            }, 2000);
        });

        text.appendChild(copyResponse);

    } else {
        text.textContent = content;
    }

    messageContent.appendChild(name);
    messageContent.appendChild(text);

    row.appendChild(avatar);
    row.appendChild(messageContent);

    messagesArea.appendChild(row);
    messagesArea.scrollTop = messagesArea.scrollHeight;
}

// CREATE NEW CHAT
async function createNewChat() {
    try {
        const response = await fetch("/api/new-chat", {
            method: "POST"
        });

        const data = await response.json();

        if (!response.ok) {
            alert(data.error || "Could not create chat.");
            return;
        }

        currentChatId = data.chat_id;

        if (chatSearchInput) chatSearchInput.value = "";

        showWelcome();
        await loadChats();
        messageInput.focus();

    } catch (error) {
        console.error(error);
        alert("Something went wrong.");
    }
}


// LOAD CHAT HISTORY
async function loadHistory(chatId) {
    try {
        const response = await fetch(`/api/history/${chatId}`);
        const data = await response.json();

        if (!response.ok) {
            alert(data.error || "Could not load chat.");
            return;
        }

        currentChatId = chatId;
        messagesArea.innerHTML = "";

        data.messages.forEach(message => {
            addMessage(message.role, message.content);
        });

        await loadChats();

    } catch (error) {
        console.error(error);
        alert("Could not load conversation.");
    }
}


// DELETE CHAT
async function deleteChat(chatId) {
    const confirmDelete = confirm("Are you sure you want to delete this chat?");
    if (!confirmDelete) return;

    try {
        const response = await fetch(`/api/delete-chat/${chatId}`, {
            method: "DELETE"
        });

        const data = await response.json();

        if (!response.ok) {
            alert(data.error || "Could not delete chat.");
            return;
        }

        if (Number(currentChatId) === Number(chatId)) {
            currentChatId = null;
            showWelcome();
        }

        await loadChats();

    } catch (error) {
        console.error(error);
        alert("Could not delete chat.");
    }
}


// SEND MESSAGE
async function sendMessage() {
    const message = messageInput.value.trim();

    if (!message || sendBtn.disabled) return;

    if (!currentChatId) {
        await createNewChat();

        if (!currentChatId) return;
    }

    const chatId = currentChatId;

    messageInput.value = "";
    messageInput.style.height = "auto";

    addMessage("user", message);

    sendBtn.disabled = true;
    sendBtn.textContent = "...";

    const loading = document.createElement("div");
    loading.className = "message-row";
    loading.textContent = "MiniAI is thinking...";

    messagesArea.appendChild(loading);

    try {
        const response = await fetch("/api/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                chat_id: chatId,
                message: message
            })
        });

        const data = await response.json();

        loading.remove();

        if (!response.ok) {
            addMessage("assistant", data.error || "Something went wrong.");
            return;
        }

        addMessage("assistant", data.reply || "No response received.");

        await loadChats();

    } catch (error) {
        loading.remove();
        addMessage("assistant", "Network error. Please try again.");

    } finally {
        sendBtn.disabled = false;
        sendBtn.textContent = "↑";
        messageInput.focus();
    }
}


// EVENTS
chatForm.addEventListener("submit", event => {
    event.preventDefault();
    sendMessage();
});

newChatBtn.addEventListener("click", createNewChat);

messageInput.addEventListener("input", () => {
    messageInput.style.height = "auto";
    messageInput.style.height =
        messageInput.scrollHeight + "px";
});


// START
loadChats();
showWelcome();
// ================= SUGGESTION BUTTONS =================

// ================= SUGGESTION BUTTONS =================

document.querySelectorAll(".suggestion").forEach((button) => {

    button.addEventListener("click", () => {

        messageInput.value = button.textContent.trim();

        // Automatically submit chat form
        document.getElementById("chatForm").requestSubmit();

    });

});