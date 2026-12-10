import { useEffect, useState } from 'react'

type Tema = 'auto' | 'claro' | 'escuro'
const PROXIMO: Record<Tema, Tema> = { auto: 'claro', claro: 'escuro', escuro: 'auto' }
const ROTULO: Record<Tema, string> = { auto: 'Tema: auto', claro: 'Tema: claro', escuro: 'Tema: escuro' }

function lerTema(): Tema {
  try {
    const t = localStorage.getItem('tema')
    return t === 'claro' || t === 'escuro' ? t : 'auto'
  } catch {
    return 'auto'
  }
}

export function BotaoTema() {
  const [tema, setTema] = useState<Tema>(lerTema)

  useEffect(() => {
    const raiz = document.documentElement
    if (tema === 'auto') delete raiz.dataset.theme
    else raiz.dataset.theme = tema === 'claro' ? 'light' : 'dark'
    try {
      if (tema === 'auto') localStorage.removeItem('tema')
      else localStorage.setItem('tema', tema)
    } catch {
      // armazenamento bloqueado: o tema vale só nesta visita
    }
  }, [tema])

  return (
    <button
      type="button"
      className="botao"
      onClick={() => setTema(PROXIMO[tema])}
      aria-label={`${ROTULO[tema]}. Clique para trocar.`}
    >
      {tema === 'auto' ? '◐ auto' : tema === 'claro' ? '○ claro' : '● escuro'}
    </button>
  )
}
