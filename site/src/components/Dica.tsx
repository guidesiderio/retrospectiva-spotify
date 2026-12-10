import { useCallback, useMemo, useState, type ReactNode } from 'react'
import { ContextoDica, type ApiDica } from './usarDica'

interface EstadoDica {
  x: number
  y: number
  titulo: string
  linhas: string[]
}

export function ProvedorDica({ children }: { children: ReactNode }) {
  const [dica, setDica] = useState<EstadoDica | null>(null)

  const mostrar = useCallback<ApiDica['mostrar']>((e, titulo, linhas = []) => {
    setDica({ x: e.clientX, y: e.clientY, titulo, linhas })
  }, [])
  const esconder = useCallback(() => setDica(null), [])
  const api = useMemo(() => ({ mostrar, esconder }), [mostrar, esconder])

  // Mantém a dica dentro da janela: vira para a esquerda perto da borda direita.
  const estilo = dica
    ? {
        left: dica.x > window.innerWidth - 280 ? dica.x - 272 : dica.x + 14,
        top: Math.max(8, dica.y - 64),
      }
    : undefined

  return (
    <ContextoDica.Provider value={api}>
      {children}
      {dica && (
        <div className="dica" style={estilo} role="status">
          <b>{dica.titulo}</b>
          {dica.linhas.map((l) => (
            <div key={l}>{l}</div>
          ))}
        </div>
      )}
    </ContextoDica.Provider>
  )
}
