// GENERATED_CONTENT_START:module_header
// Automatically generated Vuex module - Beer
// Generation time: 2026-12-05 12:08:40
// WARNING: Do not modify the content inside GENERATED_CONTENT blocks.
// beerList:{'beerId': 'number'}
// GENERATED_CONTENT_END:module_header

import api from '@/api/axios'

export default {
  namespaced: true,

  state: () => ({
    // GENERATED_CONTENT_START:state_generated_field
    beerList: [],
    // GENERATED_CONTENT_END:state_generated_field
  }),

  mutations: {
    // GENERATED_CONTENT_START:mutation_set_data
    SET_BEER(state, payload) {
      state.beerList = payload
    },
    // GENERATED_CONTENT_END:mutation_set_data
  },

  actions: {
    // GENERATED_CONTENT_START:action_fetch_data
    async fetchBeer({ commit }) {
      try {
        const response = await api.()
        commit('SET_BEER', response.data)
        return response.data
      } catch (error) {
        console.error('load Beer failed:', error)
        throw error
      }
    },
    // GENERATED_CONTENT_END:action_fetch_data
  }
}