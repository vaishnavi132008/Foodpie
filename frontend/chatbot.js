(() => {
  const api = () => (window.FOODORA_API_BASE || '').replace(/\/$/, '');
  const root = document.createElement('div'); root.id = 'foodora-chat';
  root.innerHTML = `<div id="foodora-chat-panel"><div class="fc-head"><span>🍴 FOODORA Assistant</span><button id="fc-close" aria-label="Close chat">×</button></div><div class="fc-messages" id="fc-messages"><div class="fc-msg fc-bot">Hi! I'm FOODORA's AI assistant. Ask me about our menu, restaurants, offers, payments or delivery steps. 😊</div></div><form class="fc-form" id="fc-form"><input id="fc-input" maxlength="600" placeholder="Ask something..." autocomplete="off" required><button>Send</button></form><div class="fc-note">AI answers are based on FOODORA website information.</div></div><button id="foodora-chat-toggle" aria-label="Open FOODORA assistant">💬</button>`;
  document.body.appendChild(root);
  const panel=root.querySelector('#foodora-chat-panel'), messages=root.querySelector('#fc-messages');
  root.querySelector('#foodora-chat-toggle').onclick=()=>panel.classList.toggle('open');
  root.querySelector('#fc-close').onclick=()=>panel.classList.remove('open');
  function bubble(text,who){const el=document.createElement('div');el.className='fc-msg '+(who==='user'?'fc-user':'fc-bot');el.textContent=text;messages.appendChild(el);messages.scrollTop=messages.scrollHeight;return el;}
  root.querySelector('#fc-form').addEventListener('submit',async e=>{
    e.preventDefault();const input=root.querySelector('#fc-input'),message=input.value.trim();if(!message)return;
    bubble(message,'user');input.value='';const waiting=bubble('Thinking...','bot');
    try{const base=api();if(!base||base.includes('YOUR-FOODORA'))throw new Error('Backend URL is not configured yet.');
      const res=await fetch(base+'/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message})});
      const responseText = await res.text();

console.log("Backend status:", res.status);
console.log("Backend response:", responseText);

if (!res.ok) {
    throw new Error(
        "HTTP " + res.status + ": " + responseText
    );
}

const data = JSON.parse(responseText);
waiting.textContent = data.reply || "No reply received.";waiting.textContent=data.reply||'Sorry, no reply received.';
    }catch(err){waiting.textContent = 'Error: ' + err.message;console.error(err);}
  });
})();
