export const KEY = 'asisyou-tema'

export function inicializarTema() {
  let preferencia
  try { preferencia = localStorage.getItem(KEY) } catch { /* El tema sigue funcionando sin almacenamiento. */ }
  const oscuro = preferencia === 'oscuro' || (preferencia !== 'claro' && window.matchMedia('(prefers-color-scheme: dark)').matches)
  document.documentElement.dataset.theme = oscuro ? 'dark' : 'light'
}

