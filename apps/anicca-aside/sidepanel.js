import { decideAsideAction } from "./intervention_policy.js";

const card = document.getElementById("status-card");
const btn = document.getElementById("check-btn");

btn.addEventListener("click", () => {
  const decision = decideAsideAction({
    dwellSeconds: 960,
    tabSwitchesPerMin: 4,
    focusMode: false,
    locale: navigator.language || "en",
  });
  card.textContent = decision.tool === "send_message" ? decision.content : "Quiet (pass): no intervention needed.";
});
