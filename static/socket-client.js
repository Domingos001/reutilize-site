// socket-client.js
// requires socket.io client - but Flask-SocketIO serves the client automatically at /socket.io/socket.io.js
// so this file assumes that /socket.io/socket.io.js is available.
(function(){
  if (!window.location.pathname.includes('/chat')) return;

  const script = document.createElement('script');
  script.src = '/socket.io/socket.io.js';
  script.onload = () => {
    const socket = io();
    // when user selects friend
    let currentRoom = null;
    const form = document.getElementById('chat-form');
    const input = document.getElementById('chat-input');

    document.addEventListener('click', (e) => {
      if (e.target && e.target.matches('.friend-item')) {
        const other = e.target.getAttribute('data-id');
        joinRoom(other);
      }
    });

    function joinRoom(otherId) {
      if (currentRoom) socket.emit('leave', {room: currentRoom});
      const a = parseInt(window.CURRENT_USER);
      const b = parseInt(otherId);
      currentRoom = 'room_' + Math.min(a,b) + '_' + Math.max(a,b);
      socket.emit('join', {room: currentRoom});
      // load conversation via API
      if (window.SELECTED_FRIEND != otherId) {
        window.SELECTED_FRIEND = otherId;
        fetch('/api/conversation/' + otherId).then(r=>r.json()).then(renderMessages);
      }
    }

    function renderMessages(msgs){
      const box = document.getElementById('messages');
      box.innerHTML = '';
      msgs.forEach(m=>{
        const div = document.createElement('div');
        div.classList.add('message');
        div.classList.add(m.sender_id == window.CURRENT_USER ? 'me' : 'them');
        div.innerText = m.content;
        box.appendChild(div);
      });
      box.scrollTop = box.scrollHeight;
    }

    form.addEventListener('submit', (e)=>{
      e.preventDefault();
      const otherId = window.SELECTED_FRIEND;
      const content = input.value.trim();
      if(!otherId || !content) return;
      socket.emit('send_message', {
        sender_id: window.CURRENT_USER,
        receiver_id: parseInt(otherId),
        content
      });
      // optimistic render
      const box = document.getElementById('messages');
      const div = document.createElement('div');
      div.classList.add('message','me');
      div.innerText = content;
      box.appendChild(div);
      box.scrollTop = box.scrollHeight;
      input.value = '';
    });

    socket.on('receive_message', (data) => {
      const otherId = data.sender_id == window.CURRENT_USER ? data.receiver_id : data.sender_id;
      // if in same room, render
      const box = document.getElementById('messages');
      if (!box) return;
      const div = document.createElement('div');
      div.classList.add('message', data.sender_id == window.CURRENT_USER ? 'me' : 'them');
      div.innerText = data.content;
      box.appendChild(div);
      box.scrollTop = box.scrollHeight;
    });
  };
  document.body.appendChild(script);
})();
