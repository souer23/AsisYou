import { useState } from 'react'
import Icon from './Icon'

import { KEY } from '../theme'

export default function ThemeToggle() {
  const [oscuro, setOscuro] = useState(() => document.documentElement.dataset.theme === 'dark')
  function alternar() {
    const nuevo = !oscuro
    document.documentElement.dataset.theme = nuevo ? 'dark' : 'light'
    try { localStorage.setItem(KEY, nuevo ? 'oscuro' : 'claro') } catch { /* Preferencia temporal. */ }
    setOscuro(nuevo)
  }
  return <button type="button" className="theme-toggle" aria-label={oscuro ? 'Activar modo claro' : 'Activar modo oscuro'} title={oscuro ? 'Modo claro' : 'Modo oscuro'} onClick={alternar}>
    <Icon name={oscuro ? 'sun' : 'moon'} />
  </button>
}
