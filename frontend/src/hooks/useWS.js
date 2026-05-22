import { useEffect, useRef } from "react";

let listeners = new Set();
let socket = null;

function connect() {
  if (socket) return;
  socket = new WebSocket(`ws://${location.host}/ws`);
  socket.onmessage = (e) => {
    const msg = JSON.parse(e.data);
    listeners.forEach((fn) => fn(msg));
  };
  socket.onclose = () => {
    socket = null;
    setTimeout(connect, 3000);
  };
}

export function useWS(onMessage) {
  useEffect(() => {
    connect();
    if (onMessage) {
      listeners.add(onMessage);
      return () => listeners.delete(onMessage);
    }
  }, [onMessage]);
}
