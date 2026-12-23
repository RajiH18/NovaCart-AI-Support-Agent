const chatMessages = document.getElementById("chatMessages");
const chatForm = document.getElementById("chatForm");
const messageInput = document.getElementById("messageInput");
const sendButton = document.getElementById("sendButton");
const newChat = document.getElementById("newChat");

const welcomeHTML = chatMessages.innerHTML;

let isProcessing = false;

function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function removeWelcome() {
    document.getElementById("welcome")?.remove();
}

function createElement(tag, className, content = "") {
    const element = document.createElement(tag);

    element.className = className;
    element.textContent = content;

    return element;
}

function addMessage(role, text, data = null) {

    removeWelcome();

    const wrapper = createElement(
        "div",
        `message ${role}`
    );

    const bubble = createElement("div", "bubble");

    if (role === "assistant") {

        bubble.appendChild(
            createElement(
                "div",
                "message-name",
                "✦ NovaCart AI"
            )
        );
    }

    bubble.appendChild(
        createElement("div", "message-text", text)
    );

    if (data) {

        const metadata = createElement("div", "metadata");

        const actionLabels = {
            answer: "✓ Verified Answer",
            clarify: "? Clarification Needed",
            escalate: "Human Review Required"
        };

        const action = ["answer", "clarify", "escalate"]
            .includes(data.action)
            ? data.action
            : "clarify";

        metadata.appendChild(
            createElement(
                "span",
                `tag ${action}`,
                actionLabels[action]
            )
        );

        metadata.appendChild(
            createElement(
                "span",
                "tag",
                `Confidence: ${data.confidence}`
            )
        );

        bubble.appendChild(metadata);

        if (data.sources?.length) {

            bubble.appendChild(
                createElement(
                    "div",
                    "source",
                    `Verified sources: ${data.sources.join(", ")}`
                )
            );
        }

        if (data.ticket_id) {

            bubble.appendChild(
                createElement(
                    "div",
                    "ticket",
                    `Support Ticket: ${data.ticket_id}`
                )
            );
        }
    }

    wrapper.appendChild(bubble);
    chatMessages.appendChild(wrapper);

    scrollToBottom();

    return wrapper;
}

function showTyping() {

    const typing = addMessage(
        "assistant",
        "Analyzing your request..."
    );

    typing.classList.add("typing");

    return typing;
}

async function sendMessage(message) {

    message = message.trim();

    if (!message || isProcessing) {
        return;
    }

    isProcessing = true;

    sendButton.disabled = true;
    newChat.disabled = true;
    messageInput.disabled = true;

    messageInput.value = "";

    addMessage("user", message);

    const typing = showTyping();

    try {

        const response = await fetch("/api/chat", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                message: message
            })
        });

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        const data = await response.json();

        typing.remove();

        addMessage(
            "assistant",
            data.response,
            data
        );

    } catch (error) {

        typing.remove();

        addMessage(
            "assistant",
            "The support service is temporarily unavailable. Please try again."
        );

        console.error("Chat request failed:", error);

    } finally {

        isProcessing = false;

        sendButton.disabled = false;
        newChat.disabled = false;
        messageInput.disabled = false;

        messageInput.focus();
    }
}

chatForm.addEventListener("submit", function(event) {

    event.preventDefault();

    sendMessage(messageInput.value);
});

document.addEventListener("click", function(event) {

    const button = event.target.closest("[data-message]");

    if (button) {
        sendMessage(button.dataset.message);
    }
});

newChat.addEventListener("click", function() {

    if (isProcessing) {
        return;
    }

    chatMessages.innerHTML = welcomeHTML;

    messageInput.value = "";

    messageInput.focus();
});