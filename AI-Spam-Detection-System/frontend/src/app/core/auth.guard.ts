
import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { catchError, map, of, tap } from 'rxjs';
import { AuthService } from '../services/auth.service';

export const authGuard: CanActivateFn = () => {

  const authService = inject(AuthService);
  const router = inject(Router);

  console.log('Auth Guard: Checking login session...');

  return authService.getCurrentUser().pipe(

    tap((response: any) => {
      console.log('Auth Guard response:', response);
    }),

    map((response: any) => {

      if (response?.authenticated === true) {
        console.log('Auth Guard: User authenticated');
        return true;
      }

      console.log('Auth Guard: User not authenticated');
      return router.createUrlTree(['/login']);
    }),

    catchError((error) => {

      console.error('Auth Guard API error:', error);

      return of(router.createUrlTree(['/login']));
    })

  );
};
