<template>
  <view>
    <web-view :src="appUrl"></web-view>
  </view>
</template>

<script setup>
import { appUrl } from '../../config'
</script>
