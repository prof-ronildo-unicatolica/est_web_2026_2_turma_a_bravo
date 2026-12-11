import { Component } from 'react'

// Ultima barreira: um erro de renderizacao nao deixa mais a tela em branco.
export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { falhou: false }
  }

  static getDerivedStateFromError() {
    return { falhou: true }
  }

  componentDidCatch(erro, info) {
    console.error('Erro ao exibir a pagina:', erro, info)
  }

  render() {
    if (!this.state.falhou) return this.props.children

    return (
      <div className="container py-5">
        <div className="alert alert-danger" role="alert">
          <h4 className="alert-heading">Algo deu errado</h4>
          <p>Ocorreu um erro inesperado ao exibir esta página. Seus dados não foram perdidos.</p>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => window.location.assign('/')}
          >
            Voltar ao início
          </button>
        </div>
      </div>
    )
  }
}