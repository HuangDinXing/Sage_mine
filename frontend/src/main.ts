import './assets/main.css';

import { createApp } from 'vue';
import App from './App.vue';
import router from './router';

// Vuetify
import 'vuetify/styles';
import '@mdi/font/css/materialdesignicons.css'; // Import MDI font
import { createVuetify } from 'vuetify';
import * as components from 'vuetify/components';
import * as directives from 'vuetify/directives';

const vuetify = createVuetify({
  components,
  directives,
  icons: {
    // Ensure MDI icons are configured
    defaultSet: 'mdi',
  },
});

const app = createApp(App);

app.use(router);
app.use(vuetify);

app.mount('#app');
