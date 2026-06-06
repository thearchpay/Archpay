<script setup>
import { ref, onMounted } from "vue";
import api from "../api";

const wallet = ref("lender.wallet");
const amount = ref(100);
const vault = ref(null);
const market = ref(null);
const err = ref("");

async function refresh() {
  try {
    vault.value = await api.vault();
    market.value = await api.market();
  } catch (e) { err.value = e.response?.data?.error || e.message; }
}

async function deposit() {
  err.value = "";
  try { await api.deposit(wallet.value, Number(amount.value)); await refresh(); }
  catch (e) { err.value = e.response?.data?.error || e.message; }
}

async function withdraw() {
  err.value = "";
  try { await api.withdraw(wallet.value, Number(amount.value)); await refresh(); }
  catch (e) { err.value = e.response?.data?.error || e.message; }
}

onMounted(refresh);
</script>

<template>
  <div class="card" v-if="vault">
    <h2>Lending vault</h2>
    <p class="sub">Deposit SOL to earn yield from real borrow demand. Rates rise with utilization.</p>
    <div class="stat"><span>Total deposited</span><b>{{ vault.total_deposited_sol }} SOL</b></div>
    <div class="stat"><span>Borrowed</span><b>{{ vault.total_borrowed_sol }} SOL</b></div>
    <div class="stat"><span>Available</span><b>{{ vault.available_sol }} SOL</b></div>
    <div class="stat"><span>Utilization</span><b>{{ (vault.utilization * 100).toFixed(1) }}%</b></div>
    <div class="stat"><span>Interest accrued</span><b>{{ vault.interest_accrued_sol }} SOL</b></div>
    <div class="bar" style="margin-top:12px"><span :style="{ width: (vault.utilization * 100) + '%' }"></span></div>
  </div>

  <div class="card">
    <h2>Provide liquidity</h2>
    <div class="row">
      <div><label>Wallet</label><input v-model="wallet" /></div>
      <div><label>Amount (SOL)</label><input type="number" v-model="amount" /></div>
    </div>
    <div style="display:flex;gap:12px">
      <button @click="deposit">Deposit</button>
      <button class="ghost" @click="withdraw">Withdraw</button>
    </div>
  </div>

  <div class="card" v-if="market">
    <h2>Market</h2>
    <div class="stat"><span>Base APR</span><b>{{ (market.base_apr * 100).toFixed(1) }}%</b></div>
    <div class="stat"><span>Variable (utilization)</span><b>+{{ (market.variable_rate * 100).toFixed(2) }}%</b></div>
    <div class="stat"><span>Liquidation threshold</span><b>{{ (market.liquidation_threshold * 100).toFixed(0) }}%</b></div>
    <div class="stat"><span>SOL price</span><b>${{ market.sol_price_usd }}</b></div>
  </div>

  <p class="err" v-if="err">{{ err }}</p>
</template>
