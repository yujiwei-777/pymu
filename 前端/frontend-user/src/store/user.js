import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useUserStore = defineStore('user', () => {
  const accessToken = ref(localStorage.getItem('access_token') || '')
  const refreshToken = ref(localStorage.getItem('refresh_token') || '')
  const profile = ref(null)

  const isAuthed = computed(() => !!accessToken.value)

  function setTokens(access, refresh) {
    accessToken.value = access || ''
    refreshToken.value = refresh || ''
    if (access) localStorage.setItem('access_token', access)
    else localStorage.removeItem('access_token')
    if (refresh) localStorage.setItem('refresh_token', refresh)
    else localStorage.removeItem('refresh_token')
  }

  function setProfile(p) { profile.value = p }
  function logout() { setTokens('', ''); profile.value = null }

  return { accessToken, refreshToken, profile, isAuthed, setTokens, setProfile, logout }
})

