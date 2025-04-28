import { createRouter, createWebHistory } from 'vue-router';
import HomeView from '../views/HomeView.vue';

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'new-chat',
      component: HomeView,
    },
    {
      path: '/chat/:id',
      name: 'conversation',
      component: HomeView,
      props: true,
    },
  ],
});

export default router;
