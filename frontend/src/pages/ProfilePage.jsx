import { useEffect, useState } from "react"
import { Navigate } from "react-router-dom"
import api from "../api/api"
import keycloak from "../auth/keycloak"

function ProfilePage() {
    const [profile, setProfile] = useState(null)
    const [error, setError] = useState("")
    const isLoggedIn = keycloak.authenticated

    useEffect(() => {
        if (!isLoggedIn) return

        let cancelled = false

        async function loadProfile() {
            try {
                const { data } = await api.get("/auth/me/")
                if (!cancelled) setProfile(data)
            } catch {
                if (!cancelled) setError("Nie udało się pobrać profilu.")
            }
        }

        loadProfile()

        return () => {
            cancelled = true
        }
    }, [isLoggedIn])

    if (!isLoggedIn) return <Navigate to="/login" replace />

    return (
        <main>
            <h2>Mój profil</h2>

            {error ? (
                <p role="alert">{error}</p>
            ) : profile ? (
                <>
                    <p>Użytkownik: {keycloak.tokenParsed?.preferred_username || profile.username}</p>
                    <p>E-mail: {profile.email || "Brak adresu e-mail"}</p>
                </>
            ) : (
                <p>Ładowanie profilu…</p>
            )}
        </main>
    )
}

export default ProfilePage