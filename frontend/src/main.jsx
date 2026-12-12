import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import '@fontsource-variable/inter'
import '@fontsource/russo-one/400.css'
import '@fontsource-variable/vazirmatn/wght.css'
import '@fontsource/lalezar/400.css'
import './index.css'
import './rtl.css'
import App from './App.jsx'
import { LanguageProvider, applyLang, readLang } from './i18n'

// Set language and direction before the first paint so the page never flashes the wrong way round.
applyLang(readLang())

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <LanguageProvider>
      <App />
    </LanguageProvider>
  </StrictMode>,
)
