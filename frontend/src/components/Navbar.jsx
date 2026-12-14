import keycloak from "../auth/keycloak"
import { Link } from "react-router-dom"

function Navbar() {

  const handleLogout = () => {
    keycloak.logout({ redirectUri: `${window.location.origin}/login` })
  }

  return (
    <nav style={styles.nav}>
      <div>
        <h2>Auction App</h2>
        {keycloak.authenticated ? (
          <p style={styles.user}>Zalogowany: {keycloak.tokenParsed?.preferred_username}</p>
        ) : (
          <p style={styles.user}>Nie zalogowano</p>
        )}
      </div>

      <div style={styles.links}>
        <Link to="/">Główna</Link>
        {keycloak.authenticated ? (
          <>
            <Link to="/profile" style={styles.linkButton}>
              Mój profil
            </Link>
            <button type="button" style={styles.button} onClick={handleLogout}>
              Logout
            </button>
          </>
        ) : (
          <>
            <Link to="/login">Login</Link>
            <Link to="/register">Rejestracja</Link>
          </>
        )}
      </div>
    </nav>
  )
}

const styles = {
  nav: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    padding: "20px",
    gap: "20px",
    background: "var(--code-bg)",
    borderBottom: "1px solid var(--border)",
    flexWrap: "wrap"
  },
  links: {
    display: "flex",
    gap: "15px",
    alignItems: "center"
  },
  linkButton: {
    display: "inline-flex",
    alignItems: "center",
    justifyContent: "center",
    padding: "6px 12px",
    border: "1px solid var(--border)",
    borderRadius: "10px",
    background: "var(--bg)",
    color: "var(--text)",
    textDecoration: "none",
    cursor: "pointer"
  },
  user: {
    margin: 0,
    fontSize: "0.9rem",
    color: "var(--text)"
  },
  button: {
    border: "1px solid var(--border)",
    background: "var(--bg)",
    color: "var(--text)",
    padding: "6px 12px",
    cursor: "pointer"
  }
}

export default Navbar
