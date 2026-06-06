import axios from "axios";

const api = axios.create({ baseURL: "/api" });

export default {
  market: () => api.get("/market").then((r) => r.data),
  collateral: () => api.get("/collateral").then((r) => r.data),
  vault: () => api.get("/vault").then((r) => r.data),
  deposit: (wallet, amount_sol) => api.post("/vault/deposit", { wallet, amount_sol }).then((r) => r.data),
  withdraw: (wallet, amount_sol) => api.post("/vault/withdraw", { wallet, amount_sol }).then((r) => r.data),
  credit: (wallet) => api.get(`/credit/${wallet}`).then((r) => r.data),
  simulateCredit: (body) => api.post("/credit/simulate", body).then((r) => r.data),
  quote: (body) => api.post("/loan/quote", body).then((r) => r.data),
  open: (body) => api.post("/loan/open", body).then((r) => r.data),
  plan: (wallet, message) => api.post("/loan/plan", { wallet, message }).then((r) => r.data),
  repay: (id, on_time = true) => api.post(`/loan/${id}/repay`, { on_time }).then((r) => r.data),
  loans: (wallet) => api.get("/loan/list", { params: { wallet } }).then((r) => r.data),
};
