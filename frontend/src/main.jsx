import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import PublicSite from './components/PublicSite.jsx'
import './index.css'
import App from './App.jsx'
import { inicializarTema } from './theme'
import './theme.css'
import './academic-polish.css'

inicializarTema()

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <PublicSite Portal={App} />
  </StrictMode>,
)
