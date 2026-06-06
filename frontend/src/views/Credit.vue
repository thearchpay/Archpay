<script setup>
import { ref } from "vue";
import api from "../api";

const wallet = ref("demo.wallet");
const profile = ref(null);
const err = ref("");

const labels = {
  repayment: "Repayment history",
  activity: "Loan activity",
  volume: "Borrowing volume",
  age: "Wallet age",
  collateral: "Collateral behavior",
};

async function load() {
  err.value = "";
  try { profile.value = await api.credit(wallet.value); }
  catch (e) { err.value = e.response?.data?.error || e.message; }
}
</script>

<template>
  <div class="card">
    <h2>Wallet credit reputation</h2>
    <p class="sub">An on-chain credit profile built from how a wallet actually borrows and repays.</p>
    <label>Wallet</label>
    <input v-model="wallet" />
    <button @click="load">Look up</button>
  </div>

  <div class="card" v-if="profile">
    <div style="display:flex;align-items:center;justify-content:space-between">
      <h2 style="margin:0">Score {{ profile.score }}</h2>
      <span class="pill" :class="profile.tier">{{ profile.tier }}</span>
    </div>
    <div class="bar" style="margin:14px 0 6px">
      <span :style="{ width: (profile.score / 10) + '%' }"></span>
    </div>
    <p class="muted">+{{ (profile.ltv_bonus * 100).toFixed(1) }}% LTV ·
      {{ (profile.rate_discount * 100).toFixed(0) }}% off APR at this score</p>

    <h2 style="font-size:15px;margin-top:22px">Components</h2>
    <div v-for="(v, k) in profile.components" :key="k" style="margin:12px 0">
      <div class="stat" style="border:none;padding:0 0 5px">
        <span>{{ labels[k] }}</span><b>{{ (v * 100).toFixed(0) }}%</b>
      </div>
      <div class="bar"><span :style="{ width: (v * 100) + '%' }"></span></div>
    </div>

    <h2 style="font-size:15px;margin-top:22px">Signals</h2>
    <div class="stat"><span>Wallet age</span><b>{{ profile.wallet_age_days }} days</b></div>
    <div class="stat"><span>Loans opened / repaid</span><b>{{ profile.loans_opened }} / {{ profile.loans_repaid }}</b></div>
    <div class="stat"><span>Liquidations</span><b>{{ profile.loans_liquidated }}</b></div>
    <div class="stat"><span>Total borrowed</span><b>{{ profile.total_borrowed_sol }} SOL</b></div>
    <div class="stat"><span>Avg health at repay</span><b>{{ profile.avg_health }}</b></div>
  </div>

  <p class="err" v-if="err">{{ err }}</p>
</template>
