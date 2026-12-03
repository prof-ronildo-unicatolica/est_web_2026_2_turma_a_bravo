const baseURL = 'http://localhost:8000/api/v1'

async function apiFetch(endpoint, options = {}) {
  const token = localStorage.getItem('token')

  const headers = {
    'Content-Type': 'application/json',
    ...options.headers
  }

  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  const response = await fetch(`${baseURL}${endpoint}`, {
    ...options,
    headers
  })

  if (response.status === 401) {
    localStorage.removeItem('token')

    const erro = new Error('401')
    erro.status = 401
    throw erro
  }

  if (!response.ok) {
    let mensagem = ''

    try {
      const corpo = await response.json()

      if (typeof corpo.detail === 'string') {
        mensagem = corpo.detail
      } else if (Array.isArray(corpo.detail)) {
        mensagem = corpo.detail
          .map((item) => item.msg || item.mensagem || '')
          .filter(Boolean)
          .join('; ')
      }
    } catch {
      // Resposta sem JSON: utiliza a mensagem padrao.
    }

    const erro = new Error(
      mensagem || `Erro na API: ${response.status}`
    )

    erro.status = response.status
    throw erro
  }

  if (response.status === 204 || response.status === 205) {
    return null
  }

  return response.json()
}

export { baseURL, apiFetch }