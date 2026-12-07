import { Routes, Route, Link } from 'react-router-dom'
import Sidebar from './components/Sidebar'
import Home from './pages/Home'
import Hoteis from './pages/Hoteis'
import Cidades from './pages/Cidades'
import Login from './pages/Login'
import Cadastro from './pages/Cadastro'
import Perfil from './pages/Perfil'
import ProtectedRoute from './components/ProtectedRoute'
import Admin from './pages/Admin'
import AuditoriaAdmin from './pages/AuditoriaAdmin'
import Checkout from './pages/Checkout'
import MinhasReservas from './pages/MinhasReservas'
import ReservaStatus from './pages/ReservaStatus'

export default function App() {
  return (
    <div className="bg-light min-vh-100 pb-5">
      {/* Navbar de Exemplo */}
      <nav className="navbar navbar-expand-lg navbar-dark bg-dark shadow-sm mb-4 sticky-top">
        <div className="container">
          <a className="navbar-brand d-flex align-items-center" href="#">
            <span className="fs-4 fw-bold text-primary">Rede Hoteleira</span>
            <span className="ms-2 badge bg-secondary text-wrap small">Estágio II</span>
          </a>
          <button className="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navbarNav" aria-controls="navbarNav" aria-expanded="false" aria-label="Toggle navigation">
            <span className="navbar-toggler-icon"></span>
          </button>
          <div className="collapse navbar-collapse" id="navbarNav">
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
            <div className="d-flex align-items-center gap-2">
              <Link className="btn btn-outline-primary btn-sm px-3" to="/login">
                Login
              </Link>
              <Link className="btn btn-outline-warning btn-sm px-3" to="/admin">
                Painel Admin
              </Link>
              <Link className="btn btn-primary btn-sm px-3" to="/perfil">
                Perfil
              </Link>
            </div>
          </div>
        </div>
      </nav>

      <div className="container">
        <div className="row g-4">
          <div className="col-md-3">
            <Sidebar />
          </div>

          <div className="col-md-9">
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
