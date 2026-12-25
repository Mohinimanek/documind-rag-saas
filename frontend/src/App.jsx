import {useState, useEffect} from 'react'
import Login from './components/login'
import Register from './components/Register'
import './App.css'

function App() {
  const [token, setToken] = useState(
    localStorage.getItem('access_token')
  )
  const [authPage, setAuthPage] = useState('login')
  function handleLoginSuccess(accessToken){
    localStorage.setItem('access_token', accessToken)
    setToken(accessToken)
  }
  function handleRegisterSuccess() {
    setAuthPage('login')
  }
  function handleLogout() {
    localStorage.removeItem('access_token')
    setToken(null)
  }
  const[question, setQuestion] = useState('')
  const[file, setFile] = useState(null)
  const[uploading, setUploading] = useState(false)
  const[uploadMessage, setUploadMessage] = useState('')
  const[documentId, setDocumentId] = useState(null)
  const[documents, setDocuments] = useState([])
  const [loadingDocuments, setLoadingDocuments] = useState(false)
  const [documentError, setDocumentError] = useState('')
  async function loadDocuments(){
    if (!token) return
    setLoadingDocuments(true)
    setDocumentError('')

    try {
      const apiResponse = await fetch(
        'http://127.0.0.1:8001/documents',
        {
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      )

      if(!apiResponse.ok) {
        throw new Error ('Failed to load documents:')
      }

      const data = await apiResponse.json()
      setDocuments(data)

    } catch (error) {
      setDocumentError(error.message)
    } finally {
      setLoadingDocuments(false)
    }
  }

  const[selectedDocument, setSelectedDocument] = useState(null)
  const[answer, setAnswer] = useState('')
  const[sources, setSources] = useState([])
  const[asking, setAsking] = useState(false)

  async function handleUpload() {
    if (!file){
      setUploadMessage('Please choose a PDF first.')
      return
    }

    const formData = new FormData()
    formData.append('file', file)

    setUploading(true)
    setUploadMessage('Uploading and processing your PDF...')

    try{
      const response = await fetch(
        'http://127.0.0.1:8001/documents/upload',
        {
          method : 'POST',
          headers: {
            Authorization: `Bearer ${token}`,
          },
          body : formData,
        }
      )

      const data = await response.json()

      if (!response.ok){
        throw new Error(data.detail || 'Upload Failed.')
      }

      setDocumentId(data.document_id)
      await loadDocuments()

      setUploadMessage(
  'Uploaded ' + data.filename +
  ' successfully! ' + data.chunks_created +
  ' chunks created.'
)
    } catch (error){
      setUploadMessage('Upload failed: ' + error.message)
    } finally{
      setUploading(false)
    }
  }

  useEffect(() => {
    loadDocuments()
  }, [token])

  async function handleAsk(e){
    e.preventDefault()

    if (!question.trim()) return

    setAsking(true)
    setAnswer('Thinking...')

    try{
      const response = await fetch('http://127.0.0.1:8001/ask',{
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          question: question,
          top_k: 5,
        }),
      })

      const data = await response.json()

      if(!response.ok){
        throw new Error(data.detail || 'Could not get a answer.')
      }

      setAnswer(data.answer)
      setSources(data.sources || [])
      console.log("Sources received:",data.sources)
    } catch (error) {
      setAnswer('Error:' + error.message)
    } finally {
      setAsking(false)
    }
  }


  async function handleDelete(){
    if (!selectedDocument) return

    const confirmDelete = window.confirm(
      `Are sure you want to delete ${selectedDocument.title}?`
    )

    if(!confirmDelete) return

    try{
      const response = await fetch(
        `http://127.0.0.1:8001/documents/${selectedDocument.id}`,
        {
          method: 'DELETE',
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      )

      const data = await response.json()

      if (!response.ok){
        throw new Error(data.detail || 'Delete failed')
      }

      setDocuments((prevDocuments) =>
        prevDocuments.filter(
          (doc) => doc.id !== selectedDocument.id
        )
      )

      setSelectedDocument(null)

      alert('Document deleted successfully!')
    } catch (error) {
      alert('Error:' + error.message)
    }
  }

  if(!token) {
    return authPage === 'login' ? (
      <Login
      onLoginSuccess={handleLoginSuccess}
      onSwitchToRegister={() => setAuthPage('register')}
      />
    ) : (
      <Register
      onRegisterSuccess={handleRegisterSuccess}
      onSwitchToLogin={() => setAuthPage('login')}
      />
    )
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">D</div>
          <span>DocuMind</span>
        </div>

        <button
        className="new-chat"
        onClick={() => {
          setQuestion('')
          setFile(null)
        }}
        >
          + New conversation
        </button>

        <div className="side-label"> WORKSPACE</div>
        <div className="nav-item active"> &nbsp; Ask your documents</div>
        <button
        className="nav-item"
        type="button"
        onClick={loadDocuments}
        >
          My documents
        </button>

        <div className="sidebar-bottom">
          <div className="avtar">DM</div>
          <div>
            <strong>DocuMind Workspace</strong>
            <p>Your AI Knowledge assistant</p>
          </div>

          <button type="button" onClick={handleLogout}>
            Logout
          </button>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <span>Workspace / <strong> Ask documents</strong></span>
          <span className="status"><span/> AI Assistant</span>
        </header>

        <section className="content">
          <div className="welcome">
            <div className="welcome-icon"></div>
            <p className="eyebrow">YOUR PERSONAL KNOWLEDGE SPACE</p>

            <h1>
              Make your documents<br />
              <span>work for you.</span>
            </h1>
            <p className="subtitle">
              Upload documents, ask question, and find answers grounded in your own content.
            </p>
          </div>

          <div className="upload-card">
            <div className="upload-heading">
              <div>
                <h2>Start with a document</h2>
                <p>Chosse a PDF to use as your knowledge source.</p>
              </div>
              <span className="pdf-icon">PDF</span>
            </div>

            <label className="dropzone">
              <input
              type="file"
              accept=".pdf,application/pdf"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              />
              <div className="upload-icon">↑</div>
              <strong>{file ?  file.name : 'click to choose a PDF'}</strong>
              <span>
                {file
                ?  'PDF selected'
              : 'PDF documents . choose a file from your computer'}
              </span>
            </label>

            <button
            type="button"
            onClick={handleUpload}
            disabled={!file || uploading}
            >
              {uploading ? 'uploading...' : 'Upload PDF'}
            </button>
            {uploadMessage && <p role="status">{uploadMessage}</p>}
            <p className="hint">
              Choose a PDF and click Upload PDF to process it.
            </p>
          </div>

          <div className="question-card">
            <h2>Ask a question</h2>
            <p> Explore the information in your documents.</p>

            <form onSubmit={handleAsk}>
              <textarea
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="e.g. Summarize this document or find the key projects..."
            rows={3}
            />

            <div className="question-footer">
              <span>
                {file ? 'PDF selected' : 'Choose a PDF from your computer'}
              </span>
              <button type="submit" disabled={!question.trim() || asking}>
                {asking ? 'Thinking...' : 'Ask DocuMind'}
              </button>
            </div>
           </form>

          {answer && (
            <div className="answer-card">
            <h3>DocuMind's Answer</h3>
            <p>{answer}</p>

            <h4>Sources</h4>
            {sources.map((source,index) => (
              <div className="source-card" key={index}>
                <h5>{source.document_title}</h5>
                <p>{source.content}</p>
                <small>
                  Relevance score: {Number(source.relevance_score ?? 0).toFixed(3)}
                </small>
              </div>
            ))}
            </div>
          )

          }
          </div>
            <div className="documents-card">
              <h2>My Uploaded Documents</h2>

              {!loadingDocuments && !documentError && documents.length === 0 &&(
                <p>No documents uploaded yet. Upload your first PDF to get started!</p>
              )}

              {selectedDocument && (
                <div className="selected-document-details">
                  <h3>Document details</h3>
                  <p><strong>Name:</strong> {selectedDocument.title}</p>
                  <p><strong>Description:</strong> {selectedDocument.description || 'No description available'}</p>
                  <p><strong> Document ID:</strong> {selectedDocument.id}</p>
                  <button
                  type="button"
                  className="delete-button"
                  onClick={handleDelete}
                  >
                    Delete Document
                  </button>
                   </div>
              )}
              <ul>
                {[...new Map(documents.map((doc) => [doc.title, doc])).values()].map((doc) => (
                  <li key={doc.id}>
                    <button
                    className="document-button"
                    type="button"
                    onClick={() => setSelectedDocument(doc)}
                    >
                      {doc.title}
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          <p className="footer-note">
            Retrival-augmented generation . Your knowledge, made useful.
          </p>
        </section>
      </main>
    </div>
  )
}

export default App