// GENERATED_CONTENT_START:module_header
// Automatically generated Vuex module - Women
// Generation time: 2026-11-30 21:27:52
// WARNING: Do not modify the content inside GENERATED_CONTENT blocks.
// womenList:{'womenaId': 'number'}
// GENERATED_CONTENT_END:module_header

import api from '@/api/axios'

export default {
  namespaced: true,

  state: () => ({
    // GENERATED_CONTENT_START:state_generated_field
    womenList: [],
    // GENERATED_CONTENT_END:state_generated_field
  }),

  mutations: {
    // GENERATED_CONTENT_START:mutation_set_data
    SET_WOMEN(state, payload) {
      state.womenList = payload
    },
    // GENERATED_CONTENT_END:mutation_set_data
  },

  actions: {
    // GENERATED_CONTENT_START:action_fetch_data
    async fetchWoman({ commit }) {
      try {
        const response = await api.()
        commit('SET_WOMEN', response.data)
        return response.data
      } catch (error) {
        console.error('load Women failed:', error)
        throw error
      }
    },
    // GENERATED_CONTENT_END:action_fetch_data
  }
}