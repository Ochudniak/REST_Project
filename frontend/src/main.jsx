import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import './index.css'
import keycloak from './auth/keycloak'

const root = ReactDOM.createRoot(document.getElementById('root'))

keycloak
  .init({
    onLoad: 'check-sso',
    pkceMethod: 'S256',
  })
  .then(() => {
    root.render(
      <React.StrictMode>
        <App />
      </React.StrictMode>,
    )
  })
  .catch((error) => {
    console.error('Nie udało się połączyć z Keycloak:', error)
    document.getElementById('root').textContent =
      'Nie udało się połączyć z Keycloak.'
  })