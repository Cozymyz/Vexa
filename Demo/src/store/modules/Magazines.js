// GENERATED_CONTENT_START:module_header
// Automatically generated Vuex module - Magazines
// Generation time: 2026-12-05 12:08:40
// WARNING: Do not modify the content inside GENERATED_CONTENT blocks.
// magazinesList:{'magazineId': 'number', 'magazineName': 'string'}
// GENERATED_CONTENT_END:module_header

import api from '@/api/axios'

export default {
  namespaced: true,

  state: () => ({
    // GENERATED_CONTENT_START:state_generated_field
    magazinesList: [],
    // GENERATED_CONTENT_END:state_generated_field
  }),

  mutations: {
    // GENERATED_CONTENT_START:mutation_set_data
    SET_MAGAZINES(state, payload) {
      state.magazinesList = payload
    },
    // GENERATED_CONTENT_END:mutation_set_data
  },

  actions: {
    // GENERATED_CONTENT_START:action_fetch_data
    async fetchMagazine({ commit }) {
      try {
        const response = await api.()
        commit('SET_MAGAZINES', response.data)
        return response.data
      } catch (error) {
        console.error('load Magazines failed:', error)
        throw error
      }
    },
    // GENERATED_CONTENT_END:action_fetch_data
  }
}