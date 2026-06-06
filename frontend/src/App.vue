<script setup>
import { RouterLink, RouterView } from "vue-router";
</script>

<template>
  <div class="shell">
    <header>
      <div class="brand">
        <span class="mark"></span>
        <span class="name">Archpay</span>
      </div>
      <nav>
        <RouterLink to="/borrow">Borrow</RouterLink>
        <RouterLink to="/credit">Credit</RouterLink>
        <RouterLink to="/vaults">Vaults</RouterLink>
      </nav>
      <span class="tag">Solana credit &amp; liquidity</span>
    </header>
    <main><RouterView /></main>
  </div>
</template>

<style>
:root {
  --bg: #0a0e16;
  --panel: #121826;
  --line: #1f2937;
  --text: #e5e7eb;
  --muted: #94a3b8;
  --accent: #22d3a6;
  --accent2: #f59e0b;
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--text);
  font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; }
.shell { max-width: 1000px; margin: 0 auto; padding: 0 20px; }
header { display: flex; align-items: center; gap: 24px; padding: 20px 0; border-bottom: 1px solid var(--line); }
.brand { display: flex; align-items: center; gap: 10px; }
.mark { width: 22px; height: 22px; border-radius: 50%;
  background: conic-gradient(from 220deg, #22d3a6, #06b6d4, #6366f1, #22d3a6); }
.name { font-weight: 700; font-size: 19px; letter-spacing: -0.02em; }
nav { display: flex; gap: 6px; }
nav a { color: var(--muted); text-decoration: none; padding: 7px 14px; border-radius: 8px; font-size: 14px; }
nav a:hover { color: var(--text); background: var(--panel); }
nav a.router-link-active { color: var(--accent); background: var(--panel); }
.tag { margin-left: auto; color: var(--muted); font-size: 13px; }
main { padding: 28px 0 60px; }
.card { background: var(--panel); border: 1px solid var(--line); border-radius: 14px; padding: 20px; margin-bottom: 18px; }
h2 { margin: 0 0 4px; font-size: 20px; letter-spacing: -0.02em; }
.sub { color: var(--muted); font-size: 14px; margin: 0 0 18px; }
label { display: block; font-size: 13px; color: var(--muted); margin: 12px 0 6px; }
input, select { width: 100%; background: #0b1220; border: 1px solid var(--line); color: var(--text);
  padding: 11px 12px; border-radius: 9px; font-size: 14px; }
button { background: var(--accent); color: #04221b; border: none; padding: 11px 18px;
  border-radius: 9px; font-weight: 700; cursor: pointer; font-size: 14px; margin-top: 16px; }
button:hover { filter: brightness(1.07); }
button.ghost { background: transparent; border: 1px solid var(--line); color: var(--text); }
.row { display: flex; gap: 14px; flex-wrap: wrap; }
.row > * { flex: 1; min-width: 160px; }
.stat { display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px dashed var(--line); font-size: 14px; }
.stat:last-child { border-bottom: none; }
.stat b { color: var(--accent); }
.pill { display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; }
.pill.platinum { background: #1e293b; color: #e2e8f0; }
.pill.gold { background: #422006; color: #fbbf24; }
.pill.silver { background: #1e293b; color: #cbd5e1; }
.pill.bronze { background: #292524; color: #d6a472; }
.err { color: #f87171; font-size: 13px; margin-top: 10px; }
.muted { color: var(--muted); font-size: 13px; }
pre { background: #0b1220; border: 1px solid var(--line); border-radius: 9px; padding: 14px;
  overflow-x: auto; font-size: 12.5px; color: #cbd5e1; }
.bar { height: 7px; background: #0b1220; border-radius: 999px; overflow: hidden; }
.bar > span { display: block; height: 100%; background: linear-gradient(90deg, var(--accent), var(--accent2)); }
</style>
