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
