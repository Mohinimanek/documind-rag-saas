import { useState } from 'react'

function Register({ onRegisterSuccess, onSwitchToLogin }) {
    const [email, setEmail] = useState('')
    const [password, setPassword] = useState('')
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState('')
    const [message, setMessage] = useState('')

    async function handleRegister(e){
        e.preventDefault()
        setLoading(true)
        setError('')
        setMessage('')

        try{
            const response = await fetch(
                'http://127.0.0.1:8001/auth/register',
                {
                    method:'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        email,
                        password,
                    }),
                }
            )

            const data = await response.json()

            if (!response.ok) {
                throw new Error(data.detail || 'Registration failed')
            }

            setMessage('Account created successfully!')

            onRegisterSuccess()
        } catch (error) {
            setError(error.message)
        } finally {
            setLoading(false)
        }
    }

    return (
        <div className="register-container">
            <h1>Create your DocuMind account</h1>
            <p>Register to manage your documents</p>

            <form onSubmit={handleRegister}>
                <input
                type="email"
                placeholder="Enter your email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                />

                <input
                type="password"
                placeholder="Create a password (minimum 8 characters)"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                minLength={8}
                required
                />

                <button type="submit" disabled={loading}>
                    {loading ?  'Creating account...': 'Register'}
                </button>
            </form>

            {error && <p role="alert">{error}</p>}
            {message && <p role="status">{message}</p>}

            <p>
                Already have an account? {' '}
                <button type="button" onClick={onSwitchToLogin}>
                    Login
                </button>
            </p>
        </div>
    )
}

export default Register