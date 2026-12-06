// GENERATED_CONTENT_START:module_header
// Automatically generated Vuex module - JapaneseBooks
// Generation time: 2026-12-05 12:08:40
// WARNING: Do not modify the content inside GENERATED_CONTENT blocks.
// japaneseBooks:{'bookId': 'number', 'bookName': 'string'}
// GENERATED_CONTENT_END:module_header

import api from '@/api/axios'

export default {
  namespaced: true,

  state: () => ({
    // GENERATED_CONTENT_START:state_generated_field
    japaneseBooks: [],
    // GENERATED_CONTENT_END:state_generated_field
  }),

  mutations: {
    // GENERATED_CONTENT_START:mutation_set_data
    SET_JAPANESE_BOOKS(state, payload) {
      state.japaneseBooks = payload
    },
    // GENERATED_CONTENT_END:mutation_set_data
  },

  actions: {
    // GENERATED_CONTENT_START:action_fetch_data
    async fetchJapaneseBook({ commit }) {
      try {
        const response = await api.()
        commit('SET_JAPANESE_BOOKS', response.data)
        return response.data
      } catch (error) {
        console.error('load JapaneseBooks failed:', error)
        throw error
      }
    },
    // GENERATED_CONTENT_END:action_fetch_data
  }
}