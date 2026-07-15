import { handler } from "./handler.mjs";

const lexEvent = (intentName, slots) => ({
  sessionState: {
    intent: {
      name: intentName,
      slots: Object.fromEntries(
        Object.entries(slots).map(([k, v]) => [k, { value: { interpretedValue: v } }])
      ),
    },
  },
});

let r = await handler(lexEvent("AgendarConsulta", {
  especialidade: "Cardiologia", data: "2026-07-20", horario: "14:30",
}));
console.log("Atentende:", r.messages[0].content);

const protocolo = r.messages[0].content.match(/protocolo e (\d+)/)?.[1];

r = await handler(lexEvent("RemarcarAgendamento", {
  protocolo, novaData: "2026-07-22", novoHorario: "09:00",
}));
console.log("Atendente", r.messages[0].content);

r = await handler(lexEvent("CancelarAgendamento", { protocolo }));
console.log("Atendente", r.messages[0].content);

r = await handler(lexEvent("CancelarAgendamento", { protocolo }));
console.log("Atendente", r.messages[0].content);