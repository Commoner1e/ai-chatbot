const messagesContainer = document.getElementById('messages-container');
const userInput = document.getElementById('user-input');
const sendBtn = document.getElementById('send-btn');
const newChatBtn = document.getElementById('new-chat-btn');

function appendMessage(role, content) {
    const msgDiv = document.createElement('div');
    msgDiv.className = `message ${role}-message`;
    msgDiv.innerText = content;
    messagesContainer.appendChild(msgDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

async function handleSend() {
    const text = userInput.value.trim();
    if (!text) return;

    appendMessage('user', text);
    userInput.value = '';
    userInput.style.height = 'auto';

    // Thinking indicator
    const thinking = document.createElement('div');
    thinking.className = 'message bot-message';
    thinking.innerText = 'Analyzing...';
    messagesContainer.appendChild(thinking);

    try {
        const res = await fetch('/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: text })
        });
        const data = await res.json();
        messagesContainer.removeChild(thinking);

        if (data.reply) {
            appendMessage('bot', data.reply);
        } else {
            appendMessage('bot', 'Error: ' + (data.error || 'Unknown error'));
        }
    } catch (e) {
        messagesContainer.removeChild(thinking);
        appendMessage('bot', 'Network error. Is the server running?');
    }
}

sendBtn.addEventListener('click', handleSend);
userInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        handleSend();
    }
});

newChatBtn.addEventListener('click', async () => {
    await fetch('/reset', { method: 'POST' });
    messagesContainer.innerHTML = '<div class="message bot-message">New session started. How can I assist you?</div>';
});

// Auto-expand textarea
userInput.addEventListener('input', () => {
    userInput.style.height = 'auto';
    userInput.style.height = userInput.scrollHeight + 'px';
});
