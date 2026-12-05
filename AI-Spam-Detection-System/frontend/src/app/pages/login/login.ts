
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

  // --------------------------------------------------
  // Login
  // --------------------------------------------------

  onLogin(): void {

    // Prevent multiple requests
    if (this.loading) {
      return;
    }

    // Clear previous error
    this.errorMessage = '';

    // Validate email
    if (!this.email.trim()) {

      this.errorMessage =
        'Please enter your email address.';

      return;
    }

    // Validate password
    if (!this.password) {

      this.errorMessage =
        'Please enter your password.';

      return;
    }

    // Basic email validation
    const emailPattern =
      /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

    if (!emailPattern.test(this.email.trim())) {

      this.errorMessage =
        'Please enter a valid email address.';

      return;
    }

    // Start loading
    this.loading = true;

    // Call authentication API
    this.authService.login(
      this.email.trim(),
      this.password
    ).subscribe({

      // Login successful
      next: (response) => {

        this.loading = false;

        console.log(
          'Login successful',
          response
        );

        // Navigate to Gmail connection page
        this.router.navigate(['/connection']);
      },

      // Login failed
      error: (error) => {

        this.loading = false;

        console.error(
          'Login error:',
          error
        );

        // Display backend error
        this.errorMessage =
          error?.error?.error ||
          error?.error?.message ||
          error?.message ||
          'Login failed. Please check your credentials and try again.';
      }

    });

  }

}
