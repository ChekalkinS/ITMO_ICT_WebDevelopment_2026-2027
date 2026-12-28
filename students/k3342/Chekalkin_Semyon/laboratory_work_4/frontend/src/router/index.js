import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import AccountView from '../views/AccountView.vue'
import NotFoundView from '../views/NotFoundView.vue'
import LoginView from '../views/LoginView.vue'
import RegisterView from '../views/RegisterView.vue'
import DirectoryView from '../views/DirectoryView.vue'
import AccessDeniedView from '../views/AccessDeniedView.vue'
import RoutesView from '../views/RoutesView.vue'
import AircraftView from '../views/AircraftView.vue'
import EmployeesView from '../views/EmployeesView.vue'
import CrewsView from '../views/CrewsView.vue'
import FlightsView from '../views/FlightsView.vue'
import AnalyticsView from '../views/AnalyticsView.vue'
import { session } from '../auth/session'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', name: 'home', component: HomeView },
    { path: '/login', name: 'login', component: LoginView },
    { path: '/register', name: 'register', component: RegisterView },
    { path: '/account', name: 'account', component: AccountView, meta: { requiresAuth: true } },
    { path: '/airports', component: DirectoryView, props: { kind: 'airports' }, meta: { requiresAdmin: true } },
    { path: '/aircraft-models', component: DirectoryView, props: { kind: 'models' }, meta: { requiresAdmin: true } },
    { path: '/airlines', component: DirectoryView, props: { kind: 'airlines' }, meta: { requiresAdmin: true } },
    { path: '/routes', component: RoutesView, meta: { requiresAdmin: true } },
    { path: '/aircraft', component: AircraftView, meta: { requiresAdmin: true } },
    { path: '/employees', component: EmployeesView, meta: { requiresAdmin: true } },
    { path: '/crews', component: CrewsView, meta: { requiresAdmin: true } },
    { path: '/flights', component: FlightsView, meta: { requiresAdmin: true } },
    { path: '/analytics', component: AnalyticsView, meta: { requiresAdmin: true } },
    { path: '/access-denied', component: AccessDeniedView },
    { path: '/:pathMatch(.*)*', name: 'not-found', component: NotFoundView },
  ],
})

router.beforeEach((to) => {
  if ((to.meta.requiresAuth || to.meta.requiresAdmin) && !session.user) return { name: 'login' }
  if (to.meta.requiresAdmin && !session.user.is_staff) return '/access-denied'
})

export default router
