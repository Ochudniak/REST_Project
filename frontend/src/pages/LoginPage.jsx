import keycloak from "../auth/keycloak"

function LoginPage() {

  return (
    <div style={styles.container}>
      <h2>Login</h2>
      <p>Wprowadź email użytkownika, aby się zalogować.</p>

      {keycloak.authenticated ? (
        <>
          <p>Zalogowano przez Keycloak jako {keycloak.tokenParsed?.preferred_username}</p>
          <button type="button" onClick={() => keycloak.logout()}>
            Wyloguj się
          </button>
        </>
      ) : (
        <button type="button" onClick={() => keycloak.login()}>
          Zaloguj przez Keycloak
        </button>
      )}
    </div>
  )
}

const styles = {
  container: {
    padding: "20px",
    maxWidth: "520px",
    margin: "0 auto",
    textAlign: "left"
  },
  form: {
    display: "grid",
    gap: "12px",
    marginTop: "12px"
  },
  input: {
    background: "var(--code-bg)",
    color: "var(--text)",
    border: "1px solid var(--border)",
    borderRadius: "10px",
    padding: "10px"
  },
  button: {
    background: "var(--accent)",
    color: "white",
    border: "none",
    borderRadius: "10px",
    padding: "10px 16px",
    cursor: "pointer"
  },
  error: {
    color: "#f87171",
    marginTop: "12px"
  },
  hint: {
    marginTop: "18px",
    padding: "14px",
    background: "var(--code-bg)",
    border: "1px solid var(--border)",
    borderRadius: "12px"
  }
}

export default LoginPage
