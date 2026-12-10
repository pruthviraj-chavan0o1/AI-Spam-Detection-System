
import { Component, inject } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [FormsModule, RouterLink],
  templateUrl: './login.html',
  styleUrl: './login.css'
})
export class Login {

  private readonly authService = inject(AuthService);
  private readonly router = inject(Router);

  email = '';
  password = '';

  errorMessage = '';
  loading = false;

  onLogin(): void {

    if (this.loading) {
      return;
    }

    this.errorMessage = '';

    if (!this.email.trim()) {
      this.errorMessage = 'Please enter your email address.';
      return;
    }

    if (!this.password) {
      this.errorMessage = 'Please enter your password.';
      return;
    }

    const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

    if (!emailPattern.test(this.email.trim())) {
      this.errorMessage = 'Please enter a valid email address.';
      return;
    }

    this.loading = true;

    this.authService.login({
      email: this.email.trim(),
      password: this.password
    }).subscribe({

      next: (response) => {

        this.loading = false;

        console.log('Login successful', response);

        this.router.navigate(['/connection']);
      },

      error: (error) => {

        this.loading = false;

        console.error('Login error:', error);

        this.errorMessage =
          error?.error?.error ||
          error?.error?.message ||
          error?.message ||
          'Login failed. Please check your credentials and try again.';
      }

    });
  }
}
