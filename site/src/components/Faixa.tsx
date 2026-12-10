import type { ReactNode } from 'react'

interface Props {
  numero: number
  id: string
  titulo: string
  sub?: ReactNode
  children: ReactNode
}

/** Uma seção do site, numerada como a faixa de um disco. */
export function Faixa({ numero, id, titulo, sub, children }: Props) {
  return (
    <section className="faixa" id={id} aria-labelledby={`${id}-titulo`}>
      <div className="miolo">
        <header className="faixa-cabeca">
          <span className="faixa-numero" aria-hidden="true">
            {String(numero).padStart(2, '0')}
          </span>
          <h2 id={`${id}-titulo`}>
            <span className="sr-only">Faixa {numero}: </span>
            {titulo}
          </h2>
          {sub && <p className="faixa-sub">{sub}</p>}
        </header>
        {children}
      </div>
    </section>
  )
}

interface ItemRanking {
  chave: string
  nome: string
  detalhe?: string
  valor: number
  rotulo: string
}

/** Lista numerada com barrinha proporcional ao valor (o primeiro sai em laranja). */
export function Ranking({ itens, titulo, extra }: { itens: ItemRanking[]; titulo: string; extra?: string }) {
  const maximo = Math.max(1, ...itens.map((i) => i.valor))
  return (
    <div className="bloco">
      <h3>
        <span>{titulo}</span>
        {extra && <span>{extra}</span>}
      </h3>
      <ol className="ranking">
        {itens.map((item, i) => (
          <li key={item.chave}>
            <span className="pos">{i + 1}</span>
            <span className="nome">
              {item.nome}
              {item.detalhe && <small>{item.detalhe}</small>}
            </span>
            <span className="valor">{item.rotulo}</span>
            <span className="barra-valor" aria-hidden="true">
              <i style={{ width: `${(item.valor / maximo) * 100}%` }} />
            </span>
          </li>
        ))}
      </ol>
    </div>
  )
}
