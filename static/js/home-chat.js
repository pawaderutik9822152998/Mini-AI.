
document.addEventListener("DOMContentLoaded", () => {

    // Smooth scroll for navigation
    document.querySelectorAll('a[href^="#"]').forEach(link => {
        link.addEventListener("click", function (event) {
            const target = document.querySelector(this.getAttribute("href"));

            if (target) {
                event.preventDefault();
                target.scrollIntoView({
                    behavior: "smooth",
                    block: "start"
                });
            }
        });
    });

    // Small 3D movement on hero visual
    const visual = document.querySelector(".hero-visual");

    if (visual && window.matchMedia("(pointer: fine)").matches) {
        visual.addEventListener("mousemove", event => {
            const rect = visual.getBoundingClientRect();

            const x = (event.clientX - rect.left) / rect.width - 0.5;
            const y = (event.clientY - rect.top) / rect.height - 0.5;

            const orb = visual.querySelector(".main-ai-orb");

            if (orb) {
                orb.style.transform =
                    `translate(${x * 12}px, ${y * 12}px)`;
            }
        });

        visual.addEventListener("mouseleave", () => {
            const orb = visual.querySelector(".main-ai-orb");

            if (orb) {
                orb.style.transform = "";
            }
        });
    }

});

document.addEventListener("DOMContentLoaded", () => {

    // Smooth scrolling
    document.querySelectorAll('a[href^="#"]').forEach(link => {
        link.addEventListener("click", function (event) {
            const target = document.querySelector(this.getAttribute("href"));

            if (target) {
                event.preventDefault();
                target.scrollIntoView({
                    behavior: "smooth",
                    block: "start"
                });
            }
        });
    });

    // 3D orb movement
    const visual = document.querySelector(".hero-visual");

    if (visual && window.matchMedia("(pointer: fine)").matches) {
        visual.addEventListener("mousemove", event => {
            const rect = visual.getBoundingClientRect();

            const x = (event.clientX - rect.left) / rect.width - 0.5;
            const y = (event.clientY - rect.top) / rect.height - 0.5;

            const orb = visual.querySelector(".main-ai-orb");

            if (orb) {
                orb.style.transform =
                    `translate(${x * 12}px, ${y * 12}px)`;
            }
        });

        visual.addEventListener("mouseleave", () => {
            const orb = visual.querySelector(".main-ai-orb");
            if (orb) orb.style.transform = "";
        });
    }


    // =================================
    // MINIAI REAL GPT CHAT CONNECTION
    // =================================

    const chatForm = document.getElementById("liveChatForm");
    const chatInput = document.getElementById("liveChatInput");
    const chatMessages = document.getElementById("liveChatMessages");
    const sendButton = document.getElementById("liveChatSend");

    if (!chatForm || !chatInput || !chatMessages || !sendButton) {
        return;
    }

    let currentChatId = null;

    // Add message to chat screen
    function addMessage(role, message) {

        const welcome = chatMessages.querySelector(".chat-welcome-message");

        if (welcome) {
            welcome.remove();
        }

        const messageElement = document.createElement("div");
        messageElement.className = `live-chat-message ${role}`;

        // Safe text rendering
        messageElement.textContent = message;

        chatMessages.appendChild(messageElement);

        chatMessages.scrollTop = chatMessages.scrollHeight;

        return messageElement;
    }


    // Send message to Flask backend
    chatForm.addEventListener("submit", async event => {

        event.preventDefault();

        const message = chatInput.value.trim();

        if (!message) return;

        // Show user message
        addMessage("user", message);

        chatInput.value = "";
        chatInput.disabled = true;
        sendButton.disabled = true;

        // Loading message
        const loadingMessage = addMessage(
            "assistant",
            "MiniAI is thinking..."
        );

        try {

            const response = await fetch("/api/chat", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify({
                    message: message,
                    chat_id: currentChatId
                })

            });

            const data = await response.json();

            loadingMessage.remove();

            // Login required
            if (response.status === 401) {

                addMessage(
                    "assistant",
                    "Please login first to chat with MiniAI. Redirecting to login..."
                );

                setTimeout(() => {
                    window.location.href = "/login";
                }, 1500);

                return;
            }

            if (!response.ok) {
                throw new Error(data.error || "Something went wrong.");
            }

            // Save current chat ID
            currentChatId = data.chat_id;

            // Display GPT response
            addMessage(
                "assistant",
                data.reply || "Sorry, no response received."
            );

        } catch (error) {

            loadingMessage.remove();

            addMessage(
                "assistant",
                "Error: " + error.message
            );

            console.error("MiniAI Chat Error:", error);

        } finally {

            chatInput.disabled = false;
            sendButton.disabled = false;
            chatInput.focus();

        }

    });

});
