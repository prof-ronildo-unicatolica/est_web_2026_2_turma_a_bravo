# Sprint 11 — Responsividade e UX (RNFO05, mobile-first)

## O que mudou

**Layout e navegação (`App.jsx`, `Sidebar.jsx`)**
- A barra lateral só aparece a partir de 992 px (`lg`). No celular e no tablet ela ficava empilhada acima do conteúdo e duplicava o menu superior.
- O menu do topo abre e fecha por estado do React, fecha sozinho ao trocar de tela e informa `aria-expanded`. A logo agora é um link para `/`.
- Os botões Login e Perfil ocupam a largura toda no menu aberto. O botão duplicado "Painel Admin" foi removido, pois já existe o link "Admin".
- A barra lateral ganhou o link "Minhas reservas".

**Tabelas (Cidades, Hotéis, Minhas reservas)**
- Abaixo de 576 px cada linha vira um cartão, com o nome da coluna (`data-label`) ao lado do valor, sem rolagem horizontal. Em telas maiores continua a tabela normal.

**Formulários, botões e modal**
- Abaixo de 576 px, botões e campos têm pelo menos 44 px de altura (alvo de toque), e os campos usam fonte de 16 px para o iOS não dar zoom ao focar.
- O modal de cancelamento ocupa a tela toda no celular, rola por dentro e empilha os botões.
- O resumo do checkout só fica fixo no topo em telas largas (antes cobria o conteúdo no celular).
- O rodapé do voucher empilha os botões no celular, e o botão "Ver perfil" do painel admin ocupa a largura toda.

**Carregamento (skeletons)**
- Novo `components/Skeleton.jsx` (`Skeleton`, `SkeletonLista`, `SkeletonCartao`, `SkeletonPagina`, `CarregandoSkeleton`). Cada um tem texto para leitor de tela (`role="status"`) e a animação respeita `prefers-reduced-motion`.
- Aplicado em Cidades, Hotéis, Minhas reservas, Checkout, Perfil e Voucher/status da reserva. "Verificando acesso..." ganhou um spinner.

## Testes

Navegador: Chrome, com a API simulada (respostas falsas), build de produção (`vite preview`).

| Verificação | Celular 360 | Celular 390 | Tablet 768 | Desktop 1280 |
|---|---|---|---|---|
| Sem rolagem horizontal em `/`, `/hoteis`, `/cidades`, `/checkout`, `/minhas-reservas`, `/reservas/:id`, `/perfil`, `/admin`, `/login`, `/cadastro` | OK | OK | OK | OK |

Outras verificações (390 px):
- Barra lateral oculta no celular: OK.
- Menu abre ao tocar no botão e fecha ao navegar: OK.
- Tabela de reservas vira cartões (cabeçalho oculto): OK.
- Skeleton e texto para leitor de tela presentes durante o carregamento em Cidades, Hotéis, Minhas reservas e Checkout: OK.

Também rodaram `npm test`, `eslint` (sem avisos) e `vite build`.

## Pendências
- Não foi testado em aparelhos reais nem no Safari/iOS, apenas Chrome com a tela redimensionada.
- Telas do painel de tarifas, serviços e comodidades (Sprint 10, Integrante 3) e a de auditoria ainda não estão nesta base. Devem seguir o mesmo padrão: `table-responsive` ou `tabela-cartoes` com `data-label`, `d-grid d-sm-flex` nos botões e `CarregandoSkeleton` no carregamento.
