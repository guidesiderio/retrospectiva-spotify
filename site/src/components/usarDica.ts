import { createContext, useCallback, useContext } from 'react'

export interface ApiDica {
  mostrar: (e: { clientX: number; clientY: number }, titulo: string, linhas?: string[]) => void
  esconder: () => void
}

export const ContextoDica = createContext<ApiDica>({ mostrar: () => {}, esconder: () => {} })

/** Props para um elemento que mostra a dica no hover e no foco do teclado. */
export function useDica() {
  const api = useContext(ContextoDica)
  return useCallback(
    (titulo: string, linhas: string[] = []) => ({
      onMouseMove: (e: React.MouseEvent) => api.mostrar(e, titulo, linhas),
      onMouseLeave: api.esconder,
      onFocus: (e: React.FocusEvent) => {
        const r = (e.currentTarget as HTMLElement).getBoundingClientRect()
        api.mostrar({ clientX: r.right, clientY: r.top }, titulo, linhas)
      },
      onBlur: api.esconder,
    }),
    [api],
  )
}
