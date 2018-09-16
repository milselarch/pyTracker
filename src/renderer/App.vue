<template>
  <div id="app">
    <!-- <router-view></router-view> -->
  </div>
</template>

<script>
  import History from '../history-parser.ts'

  export default {
    name: 'pytracker',
    methods: {
      created () {
        // const self = this

        async function load () {
          const hist = new History()
          await hist.read()
        }

        load()
      }
    }
  }
</script>

<style>
  /* CSS */
</style>
