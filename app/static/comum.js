// Funções usadas pela tela de gestão e pela TV.

const DIA_MS = 24 * 60 * 60 * 1000;

function esc(texto) {
  const div = document.createElement("div");
  div.textContent = texto ?? "";
  return div.innerHTML;
}

function dataISO(texto) {
  // "2026-12-05" vira data local (sem o fuso mudar o dia)
  const [a, m, d] = texto.split("-").map(Number);
  return new Date(a, m - 1, d);
}

// Texto curto do prazo: "Hoje", "Amanhã", "Atrasada 2 dias", "até 05/12"
function textoPrazo(prazo, hojeTexto, feito) {
  if (!prazo) return null;
  const dias = Math.round((dataISO(prazo) - dataISO(hojeTexto)) / DIA_MS);
  const dm = prazo.slice(8, 10) + "/" + prazo.slice(5, 7);
  if (feito) return { texto: "prazo " + dm, classe: "prazo" };
  if (dias < 0) return { texto: dias === -1 ? "Atrasada 1 dia" : `Atrasada ${-dias} dias`, classe: "atrasada" };
  if (dias === 0) return { texto: "Hoje", classe: "urgente" };
  if (dias === 1) return { texto: "Amanhã", classe: "alta" };
  return { texto: "até " + dm, classe: "prazo" };
}

const NOME_PRIORIDADE = { urgente: "Urgente", alta: "Alta", normal: "Normal", baixa: "Baixa" };
const NOME_STATUS = { a_fazer: "A fazer", fazendo: "Fazendo", feito: "Feito" };

function etiquetas(d, hoje) {
  const partes = [];
  if (d.status === "fazendo") partes.push('<span class="tag fazendo">Fazendo</span>');
  if (d.status !== "feito" && (d.prioridade === "urgente" || d.prioridade === "alta"))
    partes.push(`<span class="tag ${d.prioridade}">${NOME_PRIORIDADE[d.prioridade]}</span>`);
  const p = textoPrazo(d.prazo, hoje, d.status === "feito");
  if (p) partes.push(`<span class="tag ${p.classe}">${p.texto}</span>`);
  return partes.join(" ");
}

function iniciais(nome) {
  return nome.split(/\s+/).filter(Boolean).slice(0, 2).map(p => p[0].toUpperCase()).join("");
}

// ---------- cantinho "ao vivo" do chat (Quadro e TV) ----------
// Mostra as últimas mensagens de HOJE num canto da tela. Sem mensagem hoje, o cantinho some.
function desenharCantinhoChat(caixa, mensagens, quantas = 3) {
  const hoje = new Date().toDateString();
  const deHoje = mensagens
    .filter(m => new Date(m.criado_em + "Z").toDateString() === hoje)
    .slice(-quantas);
  const ids = deHoje.map(m => m.id).join(",");
  if (caixa.dataset.ids === ids) return;  // nada mudou: não redesenha
  const jaTinha = new Set((caixa.dataset.ids || "").split(","));
  caixa.dataset.ids = ids;
  caixa.hidden = deHoje.length === 0;
  caixa.innerHTML = '<div class="cantinho-titulo">💬 Chat da equipe</div>' + deHoje.map(m => {
    const hora = new Date(m.criado_em + "Z").toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
    const nova = jaTinha.has(String(m.id)) ? "" : " nova";  // só a que acabou de chegar ganha a animação
    // Uma linha por mensagem: "Ana 10:32 texto..." (texto longo é cortado com reticências)
    return `<div class="cantinho-msg${nova}" style="--cor:${esc(m.autor_cor)}" title="${esc(m.texto)}">
      <b>${esc(m.autor_nome)}</b> <span class="cantinho-hora">${hora}</span> ${esc(m.texto)}
    </div>`;
  }).join("");
}

// ---------- som de mensagem nova no chat ----------
// Um "plim" curto, diferente do som do lembrete de reunião.
function tocarSomChat() {
  try {
    const som = new AudioContext();
    const nota = som.createOscillator();
    const volume = som.createGain();
    nota.frequency.value = 660;
    volume.gain.setValueAtTime(0.2, som.currentTime);
    volume.gain.exponentialRampToValueAtTime(0.001, som.currentTime + 0.3);
    nota.connect(volume).connect(som.destination);
    nota.start();
    nota.stop(som.currentTime + 0.3);
  } catch { /* computador sem som: segue sem */ }
}