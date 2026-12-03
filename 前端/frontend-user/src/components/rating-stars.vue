<template>
  <div class="rate">
    <el-rate v-model="inner" allow-half :disabled="disabled" @change="onChange" />
  </div>
  
</template>

<script setup>
import { ref, watch } from 'vue'

const props = defineProps({ modelValue: { type: Number, default: 0 }, disabled: { type: Boolean, default: false } })
const emits = defineEmits(['update:modelValue', 'change'])
const inner = ref(props.modelValue)
watch(() => props.modelValue, v => inner.value = v)
function onChange(v) { emits('update:modelValue', v); emits('change', v) }
</script>

<style scoped>
.rate { display: inline-flex; align-items: center; }
</style>
