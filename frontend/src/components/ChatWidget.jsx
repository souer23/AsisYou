import { useEffect, useRef, useState } from 'react'
import { sendMessage } from '../services/api'
import './ChatWidget.css'
import Icon from './Icon'
import Asisyou from '../assets/Asisyou.png';

const welcomeMessage = {
  id: 'welcome',
  role: 'assistant',
  content: 'Puedo ayudarte a consultar tus notas, revisar tu asistencia, conocer tus evaluaciones pendientes, simular calificaciones, consultar avisos y reglamentos. ¿Qué te gustaría consultar?',
}
const suggestions = [
  '¿Qué promedio llevo?',
  '¿Cuánto llevo de asistencia?',
  '¿Qué evaluaciones tengo pendientes?',
  '¿Cómo justifico una ausencia?',
  '¿Tengo algún aviso importante?',
]

function ChatWidget({ nombreEstudiante }) {
  const [isOpen, setIsOpen] = useState(false)
  const [isExpanded, setIsExpanded] = useState(false)
  const [message, setMessage] = useState('')
  const [messages, setMessages] = useState([welcomeMessage])
  const [isLoading, setIsLoading] = useState(false)
  const [esperaLarga, setEsperaLarga] = useState(false)
  const [error, setError] = useState('')
  const inputRef = useRef(null)
  const messagesEndRef = useRef(null)

  useEffect(() => {
    if (isOpen) inputRef.current?.focus()
  }, [isOpen])

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages, isLoading])

  useEffect(() => {
    if (!isLoading) return
    const timer = window.setTimeout(() => setEsperaLarga(true), 8000)
    return () => window.clearTimeout(timer)
  }, [isLoading])

  async function handleSubmit(event) {
    event.preventDefault()
    const trimmedMessage = message.trim()
    if (!trimmedMessage || isLoading) return

    setMessages((current) => [...current, {
      id: `${Date.now()}-user`,
      role: 'user',
      content: trimmedMessage,
    }])
    setMessage('')
    setError('')
    setEsperaLarga(false)
    setIsLoading(true)
    const inicio = performance.now()

    try {
      const { reply, fuentes } = await sendMessage(trimmedMessage, { conFuentes: true })
      const restante = Math.max(0, 1000 - (performance.now() - inicio))
      if (restante > 0) await new Promise(resolve => window.setTimeout(resolve, restante))
      setMessages((current) => [...current, {
        id: `${Date.now()}-assistant`,
        role: 'assistant',
        content: reply,
        fuentes,
      }])
    } catch (requestError) {
      setError(requestError.message || 'No pudimos conectar con AsisYou. Inténtalo nuevamente.')
    } finally {
      setIsLoading(false)
      inputRef.current?.focus()
    }
  }

  async function reiniciarChat() {
    if (isLoading) return
    setError('')
    setEsperaLarga(false)
    setIsLoading(true)
    try {
      await sendMessage('Nueva conversación')
      setMessages([welcomeMessage])
      setMessage('')
    } catch (requestError) {
      setError(requestError.message || 'No se pudo reiniciar el chat.')
    } finally {
      setIsLoading(false)
      inputRef.current?.focus()
    }
  }

  function useSuggestion(suggestion) {
    setMessage(suggestion)
    inputRef.current?.focus()
  }

  return (
    <>
      {!isOpen && (
        <button className="chat-launcher" type="button" onClick={() => setIsOpen(true)} aria-label="Abrir chat de AsisYou">
          <span className="launcher-sparkle">
            <img src={Asisyou} alt="AsisYou" className="launcher-avatar" />
          </span>
          <span className="launcher-label">¿Necesitas ayuda?</span>
        </button>
      )}

      {isOpen && (
        <section className={`chat-window ${isExpanded ? 'chat-window--expanded' : ''}`} aria-label="Asistente AsisYou">
          <header className="chat-header">
            <div className="chat-brand-icon">
              <img src={Asisyou} alt="AsisYou" className="launcher-avatar" />
            </div>
            <div className="chat-header-copy"><strong>AsisYou</strong><span><i /> Asistente académico</span></div>
            <div className="chat-header-actions">
              <button type="button" onClick={reiniciarChat} disabled={isLoading} aria-label="Nueva conversación" title="Nueva conversación"><Icon name="refresh" size={19} /></button>
              <button type="button" onClick={() => setIsExpanded((expanded) => !expanded)} aria-label={isExpanded ? 'Reducir chat' : 'Ampliar chat'} title={isExpanded ? 'Reducir' : 'Ampliar'}><Icon name={isExpanded ? 'shrink' : 'expand'} size={19} /></button>
              <button type="button" onClick={() => setIsOpen(false)} aria-label="Cerrar chat" title="Cerrar"><Icon name="close" size={19} /></button>
            </div>
          </header>

          <div className="chat-context">Consultas académicas y reglamentos</div>

          <div className="chat-messages" aria-live="polite">
            <div className="chat-day-label">HOY</div>
            {messages.map((item) => (
              <div className={`message-row message-row--${item.role}`} key={item.id}>
                <div className="message-bubble">
                  <p>
                    {item.id === 'welcome' && nombreEstudiante
                      ? `¡Hola, ${nombreEstudiante}! ${item.content}`
                      : item.content}
                  </p>
                  {item.fuentes?.length > 0 && (
                    <details style={{ marginTop: 8, fontSize: 11, overflowWrap: 'anywhere' }}>
                      <summary>Fuentes indicadas por AsisYou ({item.fuentes.length})</summary>
                      <ul style={{ paddingLeft: 18, margin: '6px 0' }}>
                        {item.fuentes.map((fuente, i) => <li key={`${fuente.documento}-${fuente.fragmento}-${i}`}>{fuente.documento} · Fragmento {fuente.fragmento}</li>)}
                      </ul>
                    </details>
                  )}
                  <span className="message-time">{item.role === 'assistant' ? 'AsisYou' : 'Tú'}</span>
                </div>
              </div>
            ))}
            {isLoading && (
              <div className="message-row message-row--assistant">
                <span className="message-avatar" aria-hidden="true"><img src={Asisyou} alt="" /></span>
                <div className="message-bubble typing-bubble"><span /><span /><span /><small>{esperaLarga ? 'Procesando tu consulta…' : 'AsisYou está escribiendo…'}</small></div>
              </div>
            )}
            {error && <div className="chat-error" role="alert"><strong>No se pudo completar la solicitud.</strong><span>{error}</span><button type="button" onClick={() => setError('')}>Cerrar</button></div>}
            <div ref={messagesEndRef} />
          </div>

          {messages.length === 1 && !isLoading && (
            <div className="suggestions">
              <span>PUEDES PREGUNTARME</span>
              {suggestions.map((suggestion) => <button type="button" key={suggestion} onClick={() => useSuggestion(suggestion)}>{suggestion}<span>↗</span></button>)}
            </div>
          )}

          <form className="chat-composer" onSubmit={handleSubmit}>
            <label className="sr-only" htmlFor="asisyou-message">Escribe tu pregunta</label>
            <textarea
              id="asisyou-message"
              ref={inputRef}
              value={message}
              onChange={(event) => setMessage(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' && !event.shiftKey) {
                  event.preventDefault()
                  event.currentTarget.form?.requestSubmit()
                }
              }}
              placeholder="Escribe tu pregunta..."
              rows={1}
              disabled={isLoading}
            />
            <button className="send-button" type="submit" disabled={!message.trim() || isLoading} aria-label="Enviar mensaje"><Icon name="send" size={21} /></button>
            <div className="composer-footnote">AsisYou puede cometer errores. Verifica la información importante.</div>
          </form>
        </section>
      )}
    </>
  )
}

export default ChatWidget
