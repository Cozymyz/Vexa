// GENERATED_CONTENT_START:module_header
// Automatically generated Vuex module - Tea
// Generation time: 2026-11-30 21:36:15
// WARNING: Do not modify the content inside GENERATED_CONTENT blocks.
// teaList:{'teaId': 'number', 'teaName': 'string'}
// GENERATED_CONTENT_END:module_header

import api from '@/api/axios'

export default {
  namespaced: true,

  state: () => ({
    // GENERATED_CONTENT_START:state_generated_field
    teaList: [],
    // GENERATED_CONTENT_END:state_generated_field
  }),

  mutations: {
    // GENERATED_CONTENT_START:mutation_set_data
    SET_TEA(state, payload) {
      state.teaList = payload
    },
    // GENERATED_CONTENT_END:mutation_set_data
  },

  actions: {
    // GENERATED_CONTENT_START:action_fetch_data
    async fetchTea({ commit }) {
      try {
        const response = await api.()
        commit('SET_TEA', response.data)
        return response.data
      } catch (error) {
        console.error('load Tea failed:', error)
        throw error
      }
    },
    // GENERATED_CONTENT_END:action_fetch_data
  }
}