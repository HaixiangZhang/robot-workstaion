import { createApp } from 'vue'
import { createPinia } from 'pinia'

import '@fontsource-variable/fraunces'
import '@fontsource-variable/inter'

import App from './App.vue'
import router from './router'
import './styles/tokens.css'
import './styles/base.css'

createApp(App).use(createPinia()).use(router).mount('#app')
