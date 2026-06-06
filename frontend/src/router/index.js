import { createRouter, createWebHistory } from "vue-router";
import Borrow from "../views/Borrow.vue";
import Credit from "../views/Credit.vue";
import Vaults from "../views/Vaults.vue";

export default createRouter({
  history: createWebHistory(),
  routes: [
    { path: "/", redirect: "/borrow" },
    { path: "/borrow", component: Borrow },
    { path: "/credit", component: Credit },
    { path: "/vaults", component: Vaults },
  ],
});
