// Iconos lineales del portal. Sin fuentes de iconos ni dependencias externas.
const paths = {
  document: <><path d="M14 3H5v18h14V8l-5-5Z M14 3v6h5 M8 13h8 M8 17h6" /></>,
  home: <><path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z" /></>,
  book: <><path d="M12 6C9 3 5 3 2 4v15c4-1 7-1 10 2 3-3 6-3 10-2V4c-3-1-7-1-10 2zM12 6v15" /></>,
  grades: <><rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4V2h6v2M9 10h6M9 14h6M9 18h3"/></>,
  attendance: <><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 10h18m-13 5 3 3 5-5"/></>,
  calendar: <><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 10h18m-13 4h2m4 0h2m-8 3h2m4 0h2"/></>,
  bell: <><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4"/></>,
  chat: <><path d="M21 11a8.5 8.5 0 0 1-9 8.5 10 10 0 0 1-4-.8L3 21l1.5-5A8 8 0 0 1 3 11a9 9 0 0 1 18 0Z"/><path d="M8 11h8m-8 3h5"/></>,
  sun: <><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l2 2m10 10 2 2M19 5l-2 2M7 17l-2 2"/></>,
  moon: <path d="M20.5 15.5A9 9 0 0 1 8.5 3.5a9 9 0 1 0 12 12Z"/>,
  menu: <path d="M4 6h16M4 12h16M4 18h16"/>,
  chevron: <path d="m6 9 6 6 6-6"/>,
  refresh: <><path d="M20 7v5h-5M4 17v-5h5"/><path d="M5 9a8 8 0 0 1 13-4l2 7M19 15a8 8 0 0 1-13 4l-2-7"/></>,
  expand: <path d="M8 3H3v5m13-5h5v5M3 16v5h5m13-5v5h-5"/>,
  shrink: <path d="M3 8h5V3m13 5h-5V3M8 21v-5H3m13 5v-5h5"/>,
  close: <path d="m6 6 12 12M18 6 6 18"/>,
  send: <><path d="m12 19 0-14m-6 6 6-6 6 6"/></>,
  screen: <><rect x="3" y="3" width="18" height="13" rx="2"/><path d="M12 16v5m-4 0h8"/></>,
  building: <><rect x="4" y="3" width="16" height="18" rx="1"/><path d="M8 7h2m4 0h2m-8 4h2m4 0h2m-8 4h2m4 0h2m-6 6v-3h4v3"/></>,
  check: <path d="m5 12 4 4 10-10"/>,
  clock: <><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></>,
  arrow: <path d="M4 12h16m-6-6 6 6-6 6"/>,
  panel: <><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M9 4v16"/></>,
  swap: <path d="M3 8h18m-4-4 4 4-4 4M21 16H3m4-4-4 4 4 4"/>,
  logout: <><path d="M10 4H5v16h5m4-12 4 4-4 4m-5-4h9"/></>,
}

export default function Icon({ name, size = 20, className = '' }) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false" className={`utm-icon ${className}`}>{paths[name]}</svg>
}
