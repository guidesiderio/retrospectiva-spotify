import { Component, type ReactNode } from 'react'

interface Estado {
  erro: Error | null
}

/** Se algum gráfico quebrar com um arquivo inesperado, mostra o erro em vez de uma tela branca. */
export class Protecao extends Component<{ children: ReactNode; aoReiniciar: () => void }, Estado> {
  state: Estado = { erro: null }

  static getDerivedStateFromError(erro: Error): Estado {
    return { erro }
  }

  render() {
    if (!this.state.erro) return this.props.children
    return (
      <main className="miolo" style={{ padding: '64px 16px' }}>
        <h1 className="carregando" style={{ minHeight: 0 }}>
          O disco arranhou
        </h1>
        <p className="erro">{this.state.erro.message}</p>
        <p>
          O arquivo aberto tem um formato que o site não esperava. Gere de novo com{' '}
          <code>retrospectiva gerar</code> ou recarregue os dados originais do site.
        </p>
        <button
          type="button"
          className="botao botao-cheio"
          onClick={() => {
            this.setState({ erro: null })
            this.props.aoReiniciar()
          }}
        >
          Recarregar os dados do site
        </button>
      </main>
    )
  }
}
