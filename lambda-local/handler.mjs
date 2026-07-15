const API_URL = process.env.API_URL ?? "http://localhost:8000";

const fmtData = (iso) => {
  if (!iso) return iso;
  const [ano, mes, dia] = iso.split("T")[0].split("-");
  return `${dia}/${mes}/${ano}`;
};

const fmtHora = (h) => (h ? h.slice(0, 5) : h);

const slotValue = (slots, name) => slots?.[name]?.value?.interpretedValue ?? null;

const close = (intentName, state, message) => ({
    sessionState: { dialogAction: { type: "Close" }, intent: { name: intentName, state } },
    messages: [{ contentType: "PlainText", content: message }],
});

const erroDaApi = async (res) => {
  const corpo = await res.text().catch(() => "<corpo ilegivel>");
  console.error(`API respondeu ${res.status} em ${res.url}: ${corpo}`);
  return new Error(`API ${res.status}`);
};

export const handler = async (event) => {
    const intentName = event.sessionState.intent.name;
    const slots = event.sessionState.intent.slots;

    try {
        switch (intentName) {
            case "AgendarConsulta":
            case "AgendarExames": {
                const isConsulta = intentName === "AgendarConsulta";
                const res = await fetch(`${API_URL}/agendamentos`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        tipo: isConsulta ? "consulta" : "exame",
                        detalhe: slotValue(slots, isConsulta ? "especialidade": "tipoExame"),
                        data: slotValue(slots, "data"),
                        horario: slotValue(slots, "horario"),
                    }),
                });
                if (!res.ok) throw await erroDaApi(res);
                const ag = await res.json();
                return close(intentName, "Fulfilled",
                    `Pronto! ${isConsulta ? "Consulta" : "Exame"} de ${ag.detalhe} agendado para ${fmtData(ag.data)} as ${fmtHora(ag.horario)}. Seu protocolo e ${ag.protocolo}.`);
            }
            case "RemarcarAgendamento": {
                const protocolo = slotValue(slots, "protocolo");
                const res = await fetch(`${API_URL}/agendamentos/${protocolo}/remarcar`, {
                    method: "PATCH",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        data: slotValue(slots, "novaData"),
                        horario: slotValue(slots, "novoHorario"),
                    }),
                });
                if (res.status === 404)
                    return close(intentName, "Failed", `Nao encontrei um agendamento ativo com o protocolo ${protocolo}.`);
                if (!res.ok) throw await erroDaApi(res);
                const ag = await res.json();
                return close(intentName, "Fulfilled", `Agendamento ${protocolo} remarcado para ${fmtData(ag.data)} as ${fmtHora(ag.horario)}.`);
            }
            case "CancelarAgendamento": {
                const protocolo = slotValue(slots, "protocolo");
                const res = await fetch(`${API_URL}/agendamentos/${protocolo}/cancelar`, { method: "PATCH" });
                if (res.status === 404)
                return close(intentName, "Failed", `Nao encontrei um agendamento ativo com o protocolo ${protocolo}.`);
                if (!res.ok) throw await erroDaApi(res);
                return close(intentName, "Fulfilled", `Agendamento ${protocolo} cancelado com sucesso.`);
            }
            default:
                return close(intentName, "Failed", "Nao consegui processar sua solicitacao.");
        }
    } catch (err) {
        console.error(err);
        return close(intentName, "Failed", "Ocorreu um erro ao processar. Tente novamente.");
    }
};
