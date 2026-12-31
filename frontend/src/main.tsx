import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import './index.css'

if (import.meta.env.PROD && 'serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js').catch(() => {})
  })
}

if (import.meta.env.PROD && !window.Telegram?.WebApp?.initData &&
    (location.search === '?action=new' || window.matchMedia('(display-mode: standalone)').matches)) {
  location.replace('/quick.html')
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
