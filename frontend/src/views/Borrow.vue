<script setup>
import { ref, onMounted } from "vue";
import api from "../api";

const wallet = ref("demo.wallet");
const symbol = ref("WIF");
const amount = ref(10000);
const borrow = ref(0);
const quote = ref(null);
const assets = ref([]);
const message = ref("borrow some SOL against my WIF");
const planResult = ref(null);
const err = ref("");

onMounted(async () => {
  try { assets.value = await api.collateral(); } catch (e) { /* ignore */ }
});

async function getQuote() {
  err.value = "";
  try {
    quote.value = await api.quote({
      wallet: wallet.value, collateral_symbol: symbol.value,
      collateral_amount: Number(amount.value),
    });
    borrow.value = (quote.value.max_borrow_sol * 0.7).toFixed(2);
  } catch (e) { err.value = e.response?.data?.error || e.message; }
}

async function openLoan() {
  err.value = "";
  try {
    const loan = await api.open({
      wallet: wallet.value, collateral_symbol: symbol.value,
      collateral_amount: Number(amount.value), borrow_sol: Number(borrow.value),
    });
    planResult.value = loan;
  } catch (e) { err.value = e.response?.data?.error || e.message; }
}

async function runPlan() {
  err.value = "";
  try { planResult.value = await api.plan(wallet.value, message.value); }
  catch (e) { err.value = e.response?.data?.error || e.message; }
}
</script>

<template>
  <div class="card">
    <h2>Borrow against what you hold</h2>
    <p class="sub">Pledge approved Solana assets as collateral and draw SOL without selling your position.</p>
    <div class="row">
      <div><label>Wallet</label><input v-model="wallet" /></div>
      <div>
        <label>Collateral</label>
        <select v-model="symbol">
          <option v-for="a in assets" :key="a.symbol" :value="a.symbol">
            {{ a.symbol }} · {{ a.kind }} · LTV {{ (a.base_ltv * 100).toFixed(0) }}%
          </option>
        </select>
      </div>
      <div><label>Amount</label><input type="number" v-model="amount" /></div>
    </div>
    <button @click="getQuote">Get quote</button>
  </div>

  <div class="card" v-if="quote">
    <h2>Quote</h2>
    <div class="stat"><span>Collateral value</span><b>${{ quote.collateral_value_usd.toLocaleString() }}</b></div>
    <div class="stat"><span>Effective LTV</span><b>{{ (quote.effective_ltv * 100).toFixed(1) }}%</b></div>
    <div class="stat"><span>Max borrow</span><b>{{ quote.max_borrow_sol.toFixed(2) }} SOL</b></div>
    <div class="stat"><span>APR</span><b>{{ (quote.apr * 100).toFixed(2) }}%</b></div>
    <div class="stat"><span>Origination fee</span><b>{{ quote.origination_fee_sol.toFixed(4) }} SOL</b></div>
    <div class="stat"><span>Credit</span>
      <span class="pill" :class="quote.credit_tier">{{ quote.credit_tier }} · {{ quote.credit_score }}</span>
    </div>
    <label>Borrow amount (SOL)</label>
    <input type="number" v-model="borrow" />
    <button @click="openLoan">Open loan</button>
  </div>

  <div class="card">
    <h2>Ask the borrow agent</h2>
    <p class="sub">Plain language → a structured, priced loan.</p>
    <input v-model="message" />
    <button class="ghost" @click="runPlan">Plan loan</button>
    <p class="muted" style="margin-top:10px">Needs ARCHPAY_LLM_API_KEY on the backend.</p>
  </div>

  <div class="card" v-if="planResult">
    <h2>Result</h2>
    <pre>{{ JSON.stringify(planResult, null, 2) }}</pre>
  </div>

  <p class="err" v-if="err">{{ err }}</p>
</template>
