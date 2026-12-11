import { useEffect, useState } from 'react'
import { Routes, Route, Link, useLocation } from 'react-router-dom'
import Sidebar from './components/Sidebar'
import Home from './pages/Home'
import Hoteis from './pages/Hoteis'
import Cidades from './pages/Cidades'
import Login from './pages/Login'
import Cadastro from './pages/Cadastro'
import Perfil from './pages/Perfil'
import ProtectedRoute from './components/ProtectedRoute'
import Admin from './pages/Admin'
import AdminCadastros from './pages/AdminCadastros'
import AuditoriaAdmin from './pages/AuditoriaAdmin'
import Checkout from './pages/Checkout'
import MinhasReservas from './pages/MinhasReservas'
import ReservaStatus from './pages/ReservaStatus'
import { AvisoIndisponibilidade, OuvinteSessao } from './components/ErrosGlobais'

export default function App() {
  const [menuAberto, setMenuAberto] = useState(false)
  const { pathname } = useLocation()

  // Fecha o menu no celular ao navegar para outra tela.
  useEffect(() => {
    setMenuAberto(false)
  }, [pathname])

  return (
    <div className="bg-light min-vh-100 pb-5">
      {/* Navbar de Exemplo */}
      <nav className="navbar navbar-expand-lg navbar-dark bg-dark shadow-sm mb-4 sticky-top">
        <div className="container">
          <Link className="navbar-brand d-flex align-items-center" to="/">
            <span className="fs-4 fw-bold text-primary">Rede Hoteleira</span>
            <span className="ms-2 badge bg-secondary text-wrap small d-none d-sm-inline">Estágio II</span>
          </Link>
          <button
            className="navbar-toggler"
            type="button"
            aria-controls="navbarNav"
            aria-expanded={menuAberto}
            aria-label="Alternar menu de navegação"
            onClick={() => setMenuAberto((aberto) => !aberto)}
          >
            <span className="navbar-toggler-icon"></span>
          </button>
          <div className={`collapse navbar-collapse ${menuAberto ? 'show' : ''}`} id="navbarNav">
            <ul className="navbar-nav me-auto">
              <li className="nav-item">
                <Link className="nav-link" to="/">Início</Link>
              </li>
              <li className="nav-item">
                <Link className="nav-link" to="/hoteis">Hotéis</Link>
              </li>
              <li className="nav-item">
                <Link className="nav-link" to="/cidades">Cidades</Link>
              </li>
              <li className="nav-item">
                <Link className="nav-link" to="/checkout">Reservar</Link>
              </li>
                <li className="nav-item">
                <Link className="nav-link" to="/minhas-reservas">Minhas reservas</Link>
              </li>
              <li className="nav-item">
                <Link className="nav-link" to="/admin">Admin</Link>
              </li>
            </ul>
            <div className="d-grid d-lg-flex align-items-center gap-2 mt-2 mt-lg-0 pb-2 pb-lg-0">
              <Link className="btn btn-outline-primary btn-sm px-3" to="/login">
                Login
              </Link>
              <Link className="btn btn-primary btn-sm px-3" to="/perfil">
                Perfil
              </Link>
            </div>
          </div>
        </div>
      </nav>

      <OuvinteSessao />

      <div className="container">
        <AvisoIndisponibilidade />

        <div className="row g-4">
          <div className="col-lg-3 d-none d-lg-block">
            <Sidebar />
          </div>

          <div className="col-12 col-lg-9">
            <Routes>
              <Route path="/" element={<Home />} />
              <Route path="/hoteis" element={<Hoteis />} />
              <Route path="/cidades" element={<Cidades />} />
              <Route path="/login" element={<Login />} />
              <Route path="/cadastro" element={<Cadastro />} />
              <Route path="/perfil" element={<ProtectedRoute><Perfil /></ProtectedRoute>} />
              <Route path="/checkout" element={<ProtectedRoute><Checkout /></ProtectedRoute>} />
              <Route path="/minhas-reservas" element={<ProtectedRoute><MinhasReservas /></ProtectedRoute>} />
              <Route path="/reservas/:id" element={<ProtectedRoute><ReservaStatus /></ProtectedRoute>} />
              <Route path="/admin" element={<ProtectedRoute adminOnly><Admin /></ProtectedRoute>} />
              <Route path="/admin/cadastros" element={<ProtectedRoute adminOnly><AdminCadastros /></ProtectedRoute>} />
              <Route path="/admin/auditoria" element={<ProtectedRoute adminOnly><AuditoriaAdmin /></ProtectedRoute>} />
            </Routes>
          </div>
        </div>
      

        <footer className="mt-5 py-4 border-top text-center text-muted">
          <p className="mb-0">&copy; {new Date().getFullYear()} - Sistema de Gestão de Hotelaria. Desenvolvido pela Equipe Bravo.</p>        
        </footer>
      </div>
    </div>
  )
}
