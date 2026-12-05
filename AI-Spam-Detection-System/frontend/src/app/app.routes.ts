import { Routes } from '@angular/router';

import { Login } from './pages/login/login';
import { Register } from './pages/register/register';

import { Connection } from './pages/connection/connection';
import { Dashboard } from './pages/dashboard/dashboard';
import { Inbox } from './pages/inbox/inbox';
import { Spam } from './pages/spam/spam';
import { NotSpam } from './pages/not-spam/not-spam';
import { EmailReader } from './pages/email-reader/email-reader';
import { History } from './pages/history/history';
import { Profile } from './pages/profile/profile';

import { authGuard } from './core/auth.guard';

export const routes: Routes = [
  { path: '', redirectTo: 'dashboard', pathMatch: 'full' },

  // Public pages
  { path: 'login', component: Login },
  { path: 'register', component: Register },

  // Protected pages
  { path: 'connection', component: Connection, canActivate: [authGuard] },
  { path: 'dashboard', component: Dashboard, canActivate: [authGuard] },
  { path: 'inbox', component: Inbox, canActivate: [authGuard] },
  { path: 'spam', component: Spam, canActivate: [authGuard] },
  { path: 'not-spam', component: NotSpam, canActivate: [authGuard] },
  { path: 'email/:id', component: EmailReader, canActivate: [authGuard] },
  { path: 'history', component: History, canActivate: [authGuard] },
  { path: 'profile', component: Profile, canActivate: [authGuard] },

  { path: '**', redirectTo: 'dashboard' }
];
