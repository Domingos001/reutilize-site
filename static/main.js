// main.js
document.addEventListener('DOMContentLoaded', () => {
  const btn = document.getElementById('theme-toggle');
  if (btn) {
    btn.addEventListener('click', () => {
      const cur = document.documentElement.getAttribute('data-theme') || 'light';
      const next = cur === 'light' ? 'dark' : 'light';
      document.documentElement.setAttribute('data-theme', next);
      localStorage.setItem('theme', next);
    });
  }

  // chat friend click handler (delegated)
  document.addEventListener('click', (e) => {
    if (e.target && e.target.matches('.friend-item')) {
      const id = e.target.getAttribute('data-id');
      startChatWith(id, e.target.innerText);
    }
  });
});

function startChatWith(id, name){
  // store selected friend in global (for chat page)
  if (window.location.pathname.includes('/chat')) {
    window.SELECTED_FRIEND = id;
    document.querySelectorAll('.friend-item').forEach(x => x.classList.remove('active'));
    document.querySelector('.friend-item[data-id="'+id+'"]').classList.add('active');
    loadConversation(id);
  } else {
    window.location.href = '/chat';
  }
}

function loadConversation(id){
  fetch('/api/conversation/' + id)
    .then(r => r.json())
    .then(msgs => {
      const box = document.getElementById('messages');
      box.innerHTML = '';
      msgs.forEach(m => {
        const div = document.createElement('div');
        div.classList.add('message');
        div.classList.add(m.sender_id === window.CURRENT_USER ? 'me' : 'them');
        div.innerText = (m.sender_name ? m.sender_name + ': ' : '') + m.content;
        box.appendChild(div);
      });
      box.scrollTop = box.scrollHeight;
    });
}
