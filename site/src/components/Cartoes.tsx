import { useEffect, useMemo, useRef, useState } from 'react'
import { carregarFontesCartao, desenharCartao, nomeArquivoCartao } from '../lib/cartao'
import { dadosCartao } from '../lib/dados'
import type { Retrospectiva } from '../lib/tipos'

export function Cartoes({ ret, anos, anoInicial }: { ret: Retrospectiva; anos: number[]; anoInicial: number }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const [escolha, setEscolha] = useState<number | null>(anoInicial)
  const [aviso, setAviso] = useState('')
  const dados = useMemo(() => dadosCartao(ret, escolha), [ret, escolha])

  useEffect(() => {
    let vivo = true
    carregarFontesCartao().then(() => {
      if (vivo && canvas.current) desenharCartao(canvas.current, dados)
    })
    return () => {
      vivo = false
    }
  }, [dados])

  const gerarBlob = () =>
    new Promise<Blob | null>((resolve) => {
      const c = canvas.current
      if (!c) return resolve(null)
      c.toBlob(resolve, 'image/png')
    })

  async function baixar() {
    const blob = await gerarBlob()
    if (!blob) {
      setAviso('Não consegui gerar a imagem neste navegador.')
      return
    }
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = nomeArquivoCartao(dados)
    a.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
    setAviso('Cartão baixado.')
  }

  async function compartilhar() {
    const blob = await gerarBlob()
    if (!blob) return
    const arquivo = new File([blob], nomeArquivoCartao(dados), { type: 'image/png' })
    if (navigator.canShare?.({ files: [arquivo] })) {
      try {
        await navigator.share({ files: [arquivo], title: `Retrospectiva ${dados.titulo}` })
        setAviso('')
      } catch (e) {
        // AbortError = o usuário fechou a janela; qualquer outro erro vira download.
        if ((e as DOMException).name !== 'AbortError') {
          await baixar()
          setAviso('Não deu para compartilhar daqui; o cartão foi baixado.')
        }
      }
    } else {
      await baixar()
      setAviso('Este navegador não compartilha imagens direto; o cartão foi baixado.')
    }
  }

  return (
    <div className="cartoes">
      <canvas
        ref={canvas}
        className="cartao-previa"
        role="img"
        aria-label={`Cartão: ${dados.titulo}, ${dados.numero} ${dados.rotuloNumero}. ${dados.lista.rotulo}: ${dados.lista.itens.join(', ')}.`}
      />
      <div>
        <p style={{ marginTop: 0 }}>
          Um cartão em 1080 × 1350 para cada ano, pronto para o story ou para o grupo da família.
          Escolha o ano:
        </p>
        <div className="cartao-opcoes" role="group" aria-label="Ano do cartão">
          <button type="button" aria-pressed={escolha === null} onClick={() => setEscolha(null)}>
            Vida inteira
          </button>
          {anos.map((a) => (
            <button type="button" key={a} aria-pressed={escolha === a} onClick={() => setEscolha(a)}>
              {a}
            </button>
          ))}
        </div>
        <div className="cartao-acoes">
          <button type="button" className="botao botao-cheio" onClick={baixar}>
            Baixar PNG
          </button>
          <button type="button" className="botao" onClick={compartilhar}>
            Compartilhar
          </button>
        </div>
        <p className="nota" role="status">
          {aviso ||
            (ret.meta.demonstracao
              ? 'Os cartões de demonstração levam a faixa amarela de “dados sintéticos”.'
              : 'A imagem é gerada no seu navegador; nada é enviado para servidor nenhum.')}
        </p>
      </div>
    </div>
  )
}
