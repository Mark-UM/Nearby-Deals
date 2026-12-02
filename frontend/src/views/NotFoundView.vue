<script setup>
import Icon from '../components/Icon.vue'
</script>

<template>
  <main class="not-found">
    <Icon name="compass" :size="50" />
    <span>404 · PAGE NOT FOUND</span>
    <h1>这条街上还没有内容</h1>
    <p>返回附近，继续发现身边的优惠。</p>
    <RouterLink to="/">回到附近发现 <Icon name="arrow-up-right" :size="18" /></RouterLink>
  </main>
</template>

<style scoped>
.not-found {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 20px;
  padding: 24px;
  text-align: center;
}
.not-found > svg {
  color: var(--brand);
}
span {
  font-size: 12px;
  letter-spacing: 3px;
  color: var(--muted);
}
h1 {
  font-size: 28px;
}
p {
  color: var(--muted);
}
a {
  background: var(--brand-action);
  color: #ffffff;
  padding: 14px 22px;
  border-radius: 10px;
  font-weight: 600;
}
a:hover {
  background: var(--brand-action-hover);
}
</style>
