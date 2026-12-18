<template>
  <div class="ascii-div" aria-hidden="true">
    <div class="rule">- . . - + . . - . . - + . . - . . - + . . - . . - + . . - . . - + . . - . . - + . . -</div>
  </div>
</template>

<style scoped>
.ascii-div {
  max-width: var(--page);
  margin: 0 auto;
  padding: 0.35rem 1.25rem;
  overflow: hidden;
}
.rule {
  font-family: var(--font-mono);
  font-size: 0.58rem;
  letter-spacing: 0.12em;
  white-space: nowrap;
  color: var(--text-3);
  background: linear-gradient(
    90deg,
    var(--text-3) 0%,
    var(--text-3) 35%,
    var(--text) 50%,
    var(--text-3) 65%,
    var(--text-3) 100%
  );
  background-size: 220% 100%;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  animation: sheen 9s linear infinite;
}
@keyframes sheen {
  from {
    background-position: 100% 0;
  }
  to {
    background-position: -100% 0;
  }
}
@media (prefers-reduced-motion: reduce) {
  .rule {
    animation: none;
    color: var(--text-3);
    background: none;
    -webkit-background-clip: unset;
    background-clip: unset;
  }
}
</style>
