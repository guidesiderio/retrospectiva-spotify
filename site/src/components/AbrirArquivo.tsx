import { useRef, useState } from 'react'
import { validarRetrospectiva } from '../lib/dados'
import type { Retrospectiva } from '../lib/tipos'

/** Abre um retrospectiva.json do computador. O arquivo é lido no navegador e não sai dele. */
export function AbrirArquivo({ aoAbrir }: { aoAbrir: (r: Retrospectiva) => void }) {
  const entrada = useRef<HTMLInputElement>(null)
  const [arrastando, setArrastando] = useState(false)
  const [erro, setErro] = useState('')

  async function ler(arquivo: File | undefined) {
    if (!arquivo) return
    try {
      const texto = await arquivo.text()
      aoAbrir(validarRetrospectiva(JSON.parse(texto)))
      setErro('')
      window.scrollTo({ top: 0 })
    } catch (e) {
      setErro(e instanceof SyntaxError ? 'O arquivo não é um JSON válido.' : (e as Error).message)
    }
  }

  return (
    <div
      className={`abrir${arrastando ? ' arrastando' : ''}`}
      onDragOver={(e) => {
        e.preventDefault()
        setArrastando(true)
      }}
      onDragLeave={() => setArrastando(false)}
      onDrop={(e) => {
        e.preventDefault()
        setArrastando(false)
        void ler(e.dataTransfer.files[0])
      }}
    >
      <p>
        Rodou <code>retrospectiva gerar</code> com o seu histórico? Arraste aqui o{' '}
        <code>retrospectiva.json</code> ou escolha o arquivo. Ele é lido só no seu navegador: nada
        é enviado.
      </p>
      <button type="button" className="botao botao-cheio" onClick={() => entrada.current?.click()}>
        Abrir meu JSON
      </button>
      <input
        ref={entrada}
        type="file"
        accept="application/json,.json"
        hidden
        onChange={(e) => {
          void ler(e.target.files?.[0])
          e.target.value = ''
        }}
      />
      {erro && (
        <p className="erro" role="alert">
          {erro}
        </p>
      )}
    </div>
  )
}
