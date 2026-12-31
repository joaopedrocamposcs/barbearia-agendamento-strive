// Lógica da tela da João Barbearia.
// Serviços, horários ocupados, agendamentos e Pix vêm da API.
// Nada fica salvo no navegador como banco.
// O objeto `api` vem do api.js, carregado antes deste arquivo.

const $ = (id) => document.getElementById(id);

// Descrições e selos dos serviços da tela original, por nome do serviço.
const DETALHES_SERVICO = {
  "Corte Social / Degradê": {
    descricao: "Corte na tesoura ou máquina com fade limpo, lavagem e finalização.",
    selo: "Mais pedido",
  },
  "Barba Terapia com Toalha Quente": {
    descricao: "Alinhamento navalhado, vapor de ozônio, toalha quente e óleo hidratante.",
    selo: null,
  },
  "Combo Completo: Cabelo + Barba": {
    descricao: "Experiência completa João Barbearia: corte personalizado + barba terapia.",
    selo: "Melhor custo",
  },
  "Corte Infantil / Acabamento": {
    descricao: "Atendimento paciente para crianças ou pezinho e sobrancelha na navalha.",
    selo: null,
  },
};

const ROTULOS_STATUS = {
  aguardando_pagamento: "Aguardando sinal",
  confirmado: "Confirmado",
  pagamento_recusado: "Pagamento recusado",
  erro_pagamento: "Erro no pagamento",
};

const estado = {
  servicos: [],
  horarios: [],
  agendamentos: [],
  servicoId: null,
  horario: null,
  agendamentoAtual: null,
};

const reais = (centavos) =>
  (centavos / 100).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });

const escapar = (texto) =>
  String(texto ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));

const hojeISO = () => {
  const agora = new Date();
  const local = new Date(agora.getTime() - agora.getTimezoneOffset() * 60000);
  return local.toISOString().slice(0, 10);
};

const formatarData = (iso) => {
  if (!iso) return "--";
  const [ano, mes, dia] = iso.split("-");
  return `${dia}/${mes}/${ano}`;
};

const somarMinutos = (horario, minutos = 40) => {
  if (!horario) return "--:--";
  const [h, m] = horario.split(":").map(Number);
  const total = h * 60 + m + minutos;
  return `${String(Math.floor(total / 60) % 24).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}`;
};

const servicoEscolhido = () => estado.servicos.find((s) => s.id === estado.servicoId) || null;

const agendamentosDoDia = (data) =>
  estado.agendamentos
    .filter((a) => a.data === data && a.status !== "pagamento_recusado")
    .sort((a, b) => a.horario.localeCompare(b.horario));

const horarioOcupado = (data, horario) =>
  agendamentosDoDia(data).some((a) => a.horario === horario);

let toastTimer = null;
function mostrarToast(texto) {
  const toast = $("toast");
  toast.textContent = texto;
  toast.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { toast.hidden = true; }, 4000);
}

/* ---------- Serviços, horários e resumo ---------- */

function renderizarServicos() {
  $("servicos").innerHTML = estado.servicos.map((servico) => {
    const detalhe = DETALHES_SERVICO[servico.nome] || { descricao: "", selo: null };
    const selecionado = servico.id === estado.servicoId;
    return `
      <button type="button" class="servico${selecionado ? " selecionado" : ""}" data-servico="${Number(servico.id)}" aria-pressed="${selecionado}">
        ${detalhe.selo ? `<span class="servico-selo">${escapar(detalhe.selo)}</span>` : ""}
        <span>
          <span class="servico-topo">
            <span class="servico-nome">${escapar(servico.nome)}</span>
            <span class="servico-marca">${selecionado ? "✓" : ""}</span>
          </span>
          <span class="servico-descricao">${escapar(detalhe.descricao)}</span>
        </span>
        <span class="servico-rodape">
          <span class="servico-duracao">${Number(servico.duracao_minutos)} min • sinal de ${reais(servico.sinal_centavos)}</span>
          <span class="servico-preco">${reais(servico.preco_centavos)}</span>
        </span>
      </button>`;
  }).join("");

  document.querySelectorAll("[data-servico]").forEach((botao) => {
    botao.onclick = () => {
      estado.servicoId = Number(botao.dataset.servico);
      renderizarServicos();
      renderizarResumo();
    };
  });
}

function renderizarHorarios() {
  const data = $("data").value;
  const agora = new Date();
  const horaAtual = `${String(agora.getHours()).padStart(2, "0")}:${String(agora.getMinutes()).padStart(2, "0")}`;
  const jaPassou = (horario) => data === hojeISO() && horario <= horaAtual;
  if (estado.horario && (horarioOcupado(data, estado.horario) || jaPassou(estado.horario))) estado.horario = null;

  $("horarios").innerHTML = estado.horarios.map((horario) => {
    const ocupado = horarioOcupado(data, horario);
    const passado = jaPassou(horario);
    const indisponivel = ocupado || passado;
    const selecionado = horario === estado.horario;
    return `
      <button type="button" class="horario${selecionado ? " selecionado" : ""}${indisponivel ? " ocupado" : ""}"
        data-horario="${escapar(horario)}" aria-pressed="${selecionado}" ${indisponivel ? "disabled" : ""}>
        <span class="horario-topo">
          <time>${escapar(horario)}</time>
          <i class="bolinha ${indisponivel ? "ocupado" : "livre"}"></i>
        </span>
        <small>${ocupado ? "Ocupado" : passado ? "Já passou" : `Livre • até ${somarMinutos(horario)}`}</small>
      </button>`;
  }).join("");

  document.querySelectorAll("[data-horario]:not(:disabled)").forEach((botao) => {
    botao.onclick = () => {
      estado.horario = botao.dataset.horario;
      renderizarHorarios();
      renderizarResumo();
    };
  });
}

function renderizarResumo() {
  const servico = servicoEscolhido();
  $("resumo-servico").textContent = servico ? servico.nome : "Selecione um serviço";
  $("resumo-data").textContent = formatarData($("data").value);
  $("resumo-horario").textContent = estado.horario || "--:--";
  $("resumo-termino").textContent = somarMinutos(estado.horario);
  $("resumo-cliente").textContent = $("nome").value.trim() || "Não informado";
  $("resumo-total").textContent = reais(servico ? servico.preco_centavos : 0);
  $("resumo-sinal").textContent = reais(servico ? servico.sinal_centavos : 0);
  $("pagamento-sinal").textContent = reais(servico ? servico.sinal_centavos : 0);
}

/* ---------- Fila ao vivo (agenda de hoje, vinda da API) ---------- */

function renderizarFila() {
  const deHoje = agendamentosDoDia(hojeISO());
  const agora = new Date();
  const horaAtual = `${String(agora.getHours()).padStart(2, "0")}:${String(agora.getMinutes()).padStart(2, "0")}`;
  const naCadeira = deHoje.find(
    (a) => a.horario <= horaAtual && horaAtual < somarMinutos(a.horario),
  );
  const proximos = deHoje.filter((a) => a.horario > horaAtual);
  const primeiroLivre = estado.horarios.find((h) => h > horaAtual && !horarioOcupado(hojeISO(), h));

  $("cadeira-agora").innerHTML = naCadeira
    ? `
      <div class="cadeira">
        <div class="cadeira-topo">
          <span class="situacao atendimento">Em atendimento agora</span>
          <span>${escapar(naCadeira.horario)} → <strong class="dourado">${somarMinutos(naCadeira.horario)}</strong></span>
        </div>
        <div class="cadeira-corpo">
          <div>
            <p class="cadeira-nome">${escapar(naCadeira.servico_nome)}</p>
            <p class="cadeira-servico">Cliente na cadeira do João</p>
          </div>
          <div class="cadeira-libera">
            <small>Libera a cadeira às</small>
            <strong>${somarMinutos(naCadeira.horario)}</strong>
          </div>
        </div>
      </div>`
    : `
      <div class="cadeira cadeira-livre">
        <span class="situacao livre">Cadeira livre</span>
        <p class="cadeira-nome">Pronto para o próximo corte</p>
        <p class="cadeira-servico">${primeiroLivre
          ? `Próximo horário aberto hoje: <strong class="dourado">${escapar(primeiroLivre)}</strong>`
          : "Sem horário livre restante hoje. Escolha outro dia abaixo."}</p>
      </div>`;

  $("fila-proximos").innerHTML = proximos.length
    ? proximos.slice(0, 3).map((a, indice) => `
        <div class="fila-item">
          <span><time>${escapar(a.horario)}</time> ${escapar(a.servico_nome)}</span>
          <span class="espera">${indice === 0 ? "Próximo da vez" : `~${indice * 40} min de fila`}</span>
        </div>`).join("")
    : `<p class="texto-suave">Nenhum cliente aguardando na fila. Horários livres abaixo.</p>`;
}

/* ---------- Modais ---------- */

let focoAntesDoModal = null;
function abrirModal(id) {
  focoAntesDoModal = document.activeElement;
  $(id).hidden = false;
  const primeiro = $(id).querySelector("button, textarea");
  if (primeiro) primeiro.focus();
}
function fecharModal(id) {
  $(id).hidden = true;
  if (focoAntesDoModal) focoAntesDoModal.focus();
}
document.addEventListener("keydown", (evento) => {
  if (evento.key === "Escape" && !$("modal-confirmacao").hidden) {
    fecharModal("modal-confirmacao");
  }
});
document.querySelectorAll("[data-fechar]").forEach((botao) => {
  botao.onclick = () => fecharModal(botao.dataset.fechar);
});

/* ---------- Carregamento e confirmação ---------- */

async function carregarTudo() {
  const [{ servicos, horarios }, agendamentos] = await Promise.all([
    api.servicos(),
    api.agendamentos(),
  ]);
  estado.servicos = servicos;
  estado.horarios = horarios;
  estado.agendamentos = agendamentos;
  if (!estado.servicoId && servicos.length) estado.servicoId = servicos[0].id;
  renderizarServicos();
  renderizarHorarios();
  renderizarResumo();
  renderizarFila();
}

async function confirmarAgendamento() {
  $("mensagem").textContent = "";
  if (!estado.servicoId) return mostrarToast("Escolha um serviço.");
  if (!$("data").value) return mostrarToast("Escolha o dia.");
  if (!estado.horario) return mostrarToast("Escolha um horário livre.");
  if ($("nome").value.trim().length < 2) return mostrarToast("Informe seu nome.");
  if (!$("email").value.includes("@")) return mostrarToast("Informe um e-mail válido.");

  const botao = $("confirmar");
  botao.disabled = true;
  botao.textContent = "Reservando...";
  try {
    const agendamento = await api.criarAgendamento({
      nome_cliente: $("nome").value.trim(),
      email_cliente: $("email").value.trim(),
      servico_id: estado.servicoId,
      data: $("data").value,
      horario: estado.horario,
    });
    estado.agendamentoAtual = agendamento;

    $("recibo").innerHTML = `
      <div><span>Cliente</span><strong>${escapar(agendamento.nome_cliente)}</strong></div>
      <div><span>Serviço</span><strong>${escapar(agendamento.servico_nome)}</strong></div>
      <div><span>Dia e horário</span><strong>${escapar(formatarData(agendamento.data))} às ${escapar(agendamento.horario)} (até ${somarMinutos(agendamento.horario)})</strong></div>
      <div><span>Total</span><strong>${reais(agendamento.preco_centavos)}</strong></div>
      <div><span>Sinal via Pix</span><strong>${reais(agendamento.sinal_centavos)}</strong></div>
      <div><span>Restante na barbearia</span><strong>${reais(agendamento.preco_centavos - agendamento.sinal_centavos)}</strong></div>`;

    // O Pix nasce no servidor: sandbox real com token, simulado sem token.
    try {
      const pagamento = await api.pagarSinal(agendamento.id);
      $("pix-codigo").value = pagamento.pix_copia_e_cola || "";
      $("pix-status").textContent = !pagamento.pix_copia_e_cola
        ? "Pagamento criado, mas a gateway não devolveu o código Pix."
        : pagamento.modo_pagamento === "sandbox-simulado"
          ? "Pix de sandbox simulado, sem cobrança real. A Strive não forneceu token de staging, então este código demonstra o fluxo. Toque em Atualizar status para consultar."
          : "Aguardando pagamento do sinal em sandbox. Depois de pagar, toque em Atualizar status.";
    } catch (erro) {
      $("pix-codigo").value = "";
      $("pix-status").textContent =
        `Horário reservado, mas o Pix não foi gerado: ${erro.message}`;
    }

    abrirModal("modal-confirmacao");
    await carregarTudo();
  } catch (erro) {
    $("mensagem").textContent = erro.message;
    await carregarTudo().catch(() => {});
  } finally {
    botao.disabled = false;
    botao.textContent = "Confirmar agendamento";
  }
}

/* ---------- Eventos ---------- */

$("data").value = hojeISO();
$("data").min = hojeISO();
$("data").onchange = () => { renderizarHorarios(); renderizarResumo(); };
$("nome").oninput = renderizarResumo;
$("confirmar").onclick = confirmarAgendamento;

$("logo-link").onclick = (evento) => { evento.preventDefault(); window.scrollTo({ top: 0, behavior: "smooth" }); };
$("copiar-pix").onclick = async () => {
  if (!$("pix-codigo").value) return mostrarToast("Ainda não há código Pix para copiar.");
  try {
    await navigator.clipboard.writeText($("pix-codigo").value);
    mostrarToast("Código Pix copia e cola copiado.");
  } catch {
    $("pix-codigo").select();
    mostrarToast("Não consegui copiar sozinho. O código ficou selecionado, copie na mão.");
  }
};

$("atualizar-status").onclick = async () => {
  if (!estado.agendamentoAtual) return;
  try {
    const resultado = await api.atualizarStatus(estado.agendamentoAtual.id);
    if (resultado.pix_copia_e_cola) $("pix-codigo").value = resultado.pix_copia_e_cola;
    $("pix-status").textContent = resultado.status === "confirmado"
      ? "Sinal pago. Agendamento confirmado na João Barbearia."
      : resultado.modo_pagamento === "sandbox-simulado"
        ? "Status atual: aguardando sinal. Pix de sandbox simulado, sem cobrança real, por isso ele não confirma sozinho."
        : `Status atual: ${ROTULOS_STATUS[resultado.status] || resultado.status}.`;
    await carregarTudo();
  } catch (erro) {
    $("pix-status").textContent = erro.message;
  }
};

function atualizarRelogio() {
  const agora = new Date();
  $("relogio").textContent =
    `${String(agora.getHours()).padStart(2, "0")}:${String(agora.getMinutes()).padStart(2, "0")}`;
}
atualizarRelogio();
setInterval(atualizarRelogio, 30000);

/* Se a API não responder (servidor Python desligado), a tela avisa no
   passo 01 com o passo exato, em vez de ficar com a caixa vazia. */
function mostrarErroCarregamento(erro) {
  const aviso = `
    <p class="erro-carregamento">
      Os serviços vêm do servidor Python, que está desligado agora.<br>
      Para ligar, na pasta do projeto dê dois cliques em
      <strong>rodar.bat</strong>, ou rode no terminal:<br>
      <strong>python -m pip install -r requirements.txt</strong><br>
      <strong>python -m uvicorn backend.main:app --reload</strong><br>
      Com o servidor ligado, abra <strong>http://127.0.0.1:8000/</strong>
      ou só recarregue esta página.
      <br><button type="button" class="botao-secundario" onclick="location.reload()">
      Já liguei o servidor, carregar de novo</button>
    </p>`;
  $("servicos").innerHTML = aviso;
  $("horarios").innerHTML = aviso;
  $("cadeira-agora").innerHTML = aviso;
  $("fila-proximos").innerHTML = "";
  $("mensagem").textContent = `Não consegui carregar a agenda: ${erro.message}`;
  renderizarResumo();
}

carregarTudo().catch(mostrarErroCarregamento);
