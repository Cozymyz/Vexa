// GENERATED_CONTENT_START:module_header
// Automatically generated Vuex module - Babies
// Generation time: 2026-11-30 21:27:52
// WARNING: Do not modify the content inside GENERATED_CONTENT blocks.
// babiesList:{'babiesId': 'number'}
// GENERATED_CONTENT_END:module_header

import api from '@/api/axios'

export default {
  namespaced: true,

  state: () => ({
    // GENERATED_CONTENT_START:state_generated_field
    babiesList: [],
    // GENERATED_CONTENT_END:state_generated_field
  }),

  mutations: {
    // GENERATED_CONTENT_START:mutation_set_data
    SET_BABIES(state, payload) {
      state.babiesList = payload
    },
    // GENERATED_CONTENT_END:mutation_set_data
  },

  actions: {
    // GENERATED_CONTENT_START:action_fetch_data
    async fetchBaby({ commit }) {
      try {
        const response = await api.()
        commit('SET_BABIES', response.data)
        return response.data
      } catch (error) {
        console.error('load Babies failed:', error)
        throw error
      }
    },
    // GENERATED_CONTENT_END:action_fetch_data
  }
}