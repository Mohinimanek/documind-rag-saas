import { useState } from 'react'

function Login({ onLoginSuccess, onSwitchToRegister  }){
    const [email, setEmail] = useState('')
    const [password, setPassword] = useState('')
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState('')

    async function handleLogin(e) {
        e.preventDefault()
        setLoading(true)
        setError('')

        try {
            const formData = new URLSearchParams()
            formData.append('username', email)
            formData.append('password', password)

            const response = await fetch(
                'http://127.0.0.1:8001/auth/login',
                {
                    method: 'POST',
                    headers: {
                        'content-Type': 'application/X-WWW-form-urlencoded',
                    },
                    body: formData,
                }
            )

            const data = await response.json()

            if (!response.ok){
                throw new Error(data.detail || 'Login failed')
            }

            onLoginSuccess(data.access_token)
        } catch (error){
            setError(error.message)
        } finally {
            setLoading(false)
        }
    }

    return(
        <div className="login-container">
            <h1>Welcome to DocuMind</h1>
            <p>Login to access your documents</p>

            <form onSubmit={handleLogin}>
                <input
                type="email"
                placeholder="Enter your email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                />

                <input
                type="password"
                placeholder="Enter your password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                />

                <button type="submit" disabled={loading}>
                    {loading ?  'Logging in...': 'Login'}
                </button>
                <p>
                    Don't have an account?{' '}
                    <button type="button" onClick={onSwitchToRegister}>
                        Register
                    </button>
                </p>
            </form>

            {error && <p role="alert">{error}</p>}
        </div>
    )
}

export default Login