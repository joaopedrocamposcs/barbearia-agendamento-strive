// Chamadas para a API da João Barbearia.
// O front nunca manda preço nem gera Pix: quem calcula e fala com a
// gateway é o servidor.
// Script clássico (sem import/export) para a tela não quebrar ao abrir
// o arquivo direto: quem usa é o app.js, carregado logo depois.
//
// A API mora no servidor Python, porta 8000. Se a página for aberta
// pelo Live Server do VS Code (porta 5500) ou direto do arquivo, pedir
// "/servicos" na mesma porta dá erro 404, porque lá não tem API.
// Por isso: tenta primeiro na mesma origem e, se der 404 ou a rede
// falhar, tenta de novo em http://127.0.0.1:8000. Assim os serviços
// carregam dos dois jeitos, desde que o servidor Python esteja rodando.
const API_LOCAL = "http://127.0.0.1:8000";
let baseQueFuncionou = null;

async function tentar(base, url, opcoes) {
  const resposta = await fetch(base + url, {
    headers: { "Content-Type": "application/json" },
    ...opcoes,
  });
  const dados = await resposta.json().catch(() => ({}));
  return { resposta, dados };
}

async function chamar(url, opcoes = {}) {
  const bases = baseQueFuncionou !== null
    ? [baseQueFuncionou]
    : ["", API_LOCAL];

  let ultimoErro = null;
  for (const base of bases) {
    // Já estamos na porta da API: não faz sentido tentar de novo nela.
    if (base === API_LOCAL && window.location.port === "8000") continue;
    try {
      const { resposta, dados } = await tentar(base, url, opcoes);
      if (resposta.ok) {
        baseQueFuncionou = base;
        return dados;
      }
      const detalhe = Array.isArray(dados.detail)
        ? dados.detail.map((item) => item.msg).join(" ")
        : dados.detail;
      ultimoErro = new Error(
        detalhe || `API não respondeu como esperado (erro ${resposta.status}).`
      );
      // 404/405 na mesma origem = página aberta fora do servidor Python
      // (Live Server ou arquivo). Vale tentar a porta 8000.
      // Qualquer outro erro veio da API de verdade: mostra direto.
      if (base === "" && (resposta.status === 404 || resposta.status === 405)) {
        continue;
      }
      throw ultimoErro;
    } catch (erro) {
      if (erro === ultimoErro) throw erro;
      // Rede falhou nesta base (servidor desligado ou arquivo direto):
      // tenta a próxima.
      ultimoErro = new Error(
        "Servidor da barbearia desligado. Ligue o servidor Python e recarregue a página."
      );
    }
  }
  throw ultimoErro || new Error("Servidor da barbearia desligado.");
}

const api = {
  servicos: () => chamar("/servicos"),
  agendamentos: () => chamar("/agendamentos"),
  criarAgendamento: (dados) =>
    chamar("/agendamentos", { method: "POST", body: JSON.stringify(dados) }),
  pagarSinal: (id) => chamar(`/agendamentos/${id}/pagamento`, { method: "POST" }),
  atualizarStatus: (id) => chamar(`/agendamentos/${id}/pagamento`),
};
