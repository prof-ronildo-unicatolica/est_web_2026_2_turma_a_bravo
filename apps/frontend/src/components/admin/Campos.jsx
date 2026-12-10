import { TIPOS_COBRANCA } from '../../utils/admin'

function Campo({ id, rotulo, erro, children }) {
  return (
    <div className="mb-3">
      <label className="form-label" htmlFor={id}>
        {rotulo}
      </label>
      {children}
      {erro && <div className="invalid-feedback d-block">{erro}</div>}
    </div>
  )
}

function classe(erro) {
  return `form-control${erro ? ' is-invalid' : ''}`
}

function SelectHotel({ valores, erros, onChange, hoteis }) {
  return (
    <Campo id="campo-hotel" rotulo="Hotel" erro={erros.hotel_id}>
      <select
        id="campo-hotel"
        className={`form-select${erros.hotel_id ? ' is-invalid' : ''}`}
        value={valores.hotel_id}
        onChange={(e) => onChange('hotel_id', e.target.value)}
      >
        <option value="">Selecione...</option>
        {hoteis.map((hotel) => (
          <option key={hotel.id} value={hotel.id}>
            {hotel.nome}
          </option>
        ))}
      </select>
    </Campo>
  )
}

function CampoTexto({ id, rotulo, campo, valores, erros, onChange, ...extras }) {
  return (
    <Campo id={id} rotulo={rotulo} erro={erros[campo]}>
      <input
        id={id}
        className={classe(erros[campo])}
        value={valores[campo]}
        onChange={(e) => onChange(campo, e.target.value)}
        {...extras}
      />
    </Campo>
  )
}

export function CamposComodidade({ valores, erros, onChange }) {
  const props = { valores, erros, onChange }
  return (
    <>
      <CampoTexto id="campo-nome" rotulo="Nome" campo="nome" maxLength={80} {...props} />
      <CampoTexto
        id="campo-descricao"
        rotulo="Descrição (opcional)"
        campo="descricao"
        maxLength={255}
        {...props}
      />
    </>
  )
}

export function CamposServico({ valores, erros, onChange, contexto }) {
  const props = { valores, erros, onChange }
  return (
    <>
      <SelectHotel {...props} hoteis={contexto.hoteis} />
      <CampoTexto id="campo-nome" rotulo="Nome" campo="nome" maxLength={100} {...props} />
      <CampoTexto
        id="campo-descricao"
        rotulo="Descrição (opcional)"
        campo="descricao"
        maxLength={255}
        {...props}
      />
      <div className="row">
        <div className="col-md-6">
          <CampoTexto
            id="campo-preco"
            rotulo="Preço (R$)"
            campo="preco"
            inputMode="decimal"
            placeholder="50,00"
            {...props}
          />
        </div>
        <div className="col-md-6">
          <Campo id="campo-cobranca" rotulo="Tipo de cobrança" erro={erros.tipo_cobranca}>
            <select
              id="campo-cobranca"
              className={`form-select${erros.tipo_cobranca ? ' is-invalid' : ''}`}
              value={valores.tipo_cobranca}
              onChange={(e) => onChange('tipo_cobranca', e.target.value)}
            >
              {TIPOS_COBRANCA.map((tipo) => (
                <option key={tipo.valor} value={tipo.valor}>
                  {tipo.rotulo}
                </option>
              ))}
            </select>
          </Campo>
        </div>
      </div>
    </>
  )
}

export function CamposTarifa({ valores, erros, onChange, contexto }) {
  const props = { valores, erros, onChange }
  return (
    <>
      <SelectHotel {...props} hoteis={contexto.hoteis} />
      <CampoTexto id="campo-nome" rotulo="Nome" campo="nome" maxLength={100} {...props} />
      <div className="row">
        <div className="col-md-4">
          <CampoTexto
            id="campo-inicio"
            rotulo="Data inicial"
            campo="data_inicio"
            type="date"
            {...props}
          />
        </div>
        <div className="col-md-4">
          <CampoTexto
            id="campo-fim"
            rotulo="Data final"
            campo="data_fim"
            type="date"
            {...props}
          />
        </div>
        <div className="col-md-4">
          <CampoTexto
            id="campo-percentual"
            rotulo="Ajuste (%)"
            campo="percentual_ajuste"
            inputMode="decimal"
            placeholder="20,00"
            {...props}
          />
        </div>
      </div>
    </>
  )
}